"use strict";

const player = document.getElementById("player");
const stage = document.getElementById("stage");
const play = document.getElementById("play");
const speed = document.getElementById("speed");
const seek = document.getElementById("seek");
const clock = document.getElementById("clock");
const steps = document.getElementById("steps");
const readout = document.getElementById("readout");
const full = document.getElementById("full");
const languageButton = document.getElementById("language");
const resources = document.getElementById("resources");
const message = document.getElementById("error");
const nav = Array.from(document.querySelectorAll("#chapters a"));
const chapterOrder = nav.map(link => link.hash.slice(1));
const sequence = document.getElementById("sequence");
const graphics = new Map();
const descriptions = {
  coverage: [
    "点击站点或柱形可查看该步覆盖率。路线用于演示单频道巡测，动画时长不计入模拟器耗时。",
    "Select a station or bar to see cumulative coverage on one channel. Playback time is independent of the simulator clock."
  ],
  localization: [
    "点击折线上的测量点可查看定位区域。案例 C 采用 ±1° 误差界，第三次观测后比较两个清除位置。",
    "Select a point on the curve to inspect the feasible region. Case C uses a ±1° error bound and compares two positions after the third bearing."
  ],
  station: [
    "在图中拖动红色指针调整偏角。步长固定为 707.107 m，偏角超过 68.295° 后无法保证仍能接收信号。",
    "Drag the red pointer to adjust the heading. For a 707.107 m step, reception is guaranteed only up to an offset of 68.295°."
  ],
  directional: [
    "在图中拖动红色指针调整发射朝向。干扰源位于 (1800, 0) m，21 个测站中有 3 个位于 1000 m 以内。",
    "Drag the red pointer to rotate the emission sector. Three of the 21 stations lie within 1000 m of the source at (1800, 0) m."
  ]
};
const narrow = matchMedia("(max-width: 700px)");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let graphic, duration, cues, labels;
let seconds = 0, current = -1, running = !reduced.matches, frameId, last;
let requestNumber = 0;
let dial, angleLabel, pointer, stationNotes, liveNote, selection;
let chapterKey, translateScene;
let language = languageFromUrl();
const tr = (zh, en) => language === "en" ? en : zh;
const translatePage = bindTranslations(document);
const meta = document.querySelector('meta[name="description"]');
const chineseDescription = meta.content;

function languageFromUrl() {
  const lang = new URL(location.href).searchParams.get("lang");
  return /^en(?:-|$)/i.test(lang || "") ? "en" : "zh";
}

// 保留最初的中文节点，切换时无需重新下载 SVG 或重启动画。
function bindTranslations(root) {
  const bindings = [];
  for (const [key, attr] of [["data-en", null], ["data-aria-en", "aria-label"], ["data-title-en", "title"]]) {
    for (const el of root.querySelectorAll("[" + key + "]")) {
      const zh = attr ? el.getAttribute(attr) : el.textContent;
      const en = el.getAttribute(key);
      bindings.push(() => {
        if (attr) el.setAttribute(attr, tr(zh, en));
        else el.textContent = tr(zh, en);
      });
    }
  }
  return () => bindings.forEach(render => render());
}

function labelControls() {
  play.setAttribute("aria-label", running ? tr("暂停", "Pause") : tr("播放", "Play"));
  full.setAttribute("aria-label", document.fullscreenElement ? tr("退出全屏", "Exit fullscreen") : tr("全屏", "Fullscreen"));
}

function labelScene() {
  translateScene();
  labels = tr(graphic.dataset.labels, graphic.dataset.labelsEn).split("|");
  for (const [i, button] of Array.from(steps.children).entries()) button.textContent = labels[i];
  document.getElementById("note").textContent = tr(...descriptions[chapterKey]);
  selection = null;
  draw(seconds);
}

function setLanguage(lang) {
  language = lang;
  document.documentElement.lang = tr("zh-CN", "en");
  translatePage();
  document.title = document.querySelector("h1").textContent + " · CUMCM 2026 B";
  meta.content = tr(chineseDescription, "Explore bearing triangulation, station placement and radio coverage with four interactive animations.");
  languageButton.lang = tr("en", "zh-CN");
  languageButton.textContent = tr("EN", "中文");
  languageButton.title = tr("Switch to English", "切换到中文");
  languageButton.setAttribute("aria-label", languageButton.title);
  message.textContent = tr("动画未能加载。请使用 HTTP 服务打开演示页并检查 SVG 文件。",
                           "Could not load the animation. Serve the demo over HTTP and check the SVG files.");
  labelControls();
  if (graphic) labelScene();
}

languageButton.addEventListener("click", () => {
  const url = new URL(location.href);
  url.searchParams.set("lang", tr("en", "zh"));
  history.replaceState(history.state, "", url);
  setLanguage(languageFromUrl());
});

window.addEventListener("popstate", () => {
  const lang = languageFromUrl();
  if (lang !== language) setLanguage(lang);
});

function layout() {
  if (!graphic) return;
  const mobile = narrow.matches;
  const height = mobile ? 980 : 548;
  const width = mobile ? 584 : 1120;
  graphic.setAttribute("viewBox", "0 0 " + width + " " + height);
  graphic.setAttribute("width", String(width));
  graphic.setAttribute("height", String(height));
  graphic.querySelector("#paper").setAttribute("height", String(height));
  graphic.querySelector("#info").setAttribute("transform", mobile ? "translate(39 400) scale(1.12)" : "translate(626 0)");
  graphic.querySelector("#divide").setAttribute("d", mobile ? "M40 553H544" : "M584 36V512");
}

function stationFeedback(angle, activeIndex) {
  for (const [i, group] of stationNotes.entries()) {
    group.style.display = i === activeIndex ? "" : "none";
  }
  liveNote.style.display = activeIndex < 0 ? "" : "none";
  if (activeIndex >= 0) return;
  // 三个圆心分别为首站和偏离首次示向 ±1° 的两个边界点。
  const radius = 1000;
  const step = Math.hypot(500, 500);
  const phi = angle * Math.PI / 180;
  const epsilon = Math.PI / 180;
  const x = step * Math.cos(phi), y = step * Math.sin(phi);
  const dx = x - radius * Math.cos(epsilon);
  const dy = radius * Math.sin(epsilon);
  const far = Math.max(step, Math.hypot(dx, y-dy), Math.hypot(dx, y+dy));
  const [heading, distance, margin] = liveNote.querySelectorAll("text");
  const inside = far <= radius;
  heading.textContent = inside ? tr("位于三圆盘交集内", "Inside all three disks") :
                                tr("超出保证接收的范围", "Reception no longer guaranteed");
  distance.textContent = tr("第二站到三个圆心的最大距离为 ", "Distance to the farthest center: ") + far.toFixed(2) + tr(" m。", " m.");
  const diff = Math.abs(radius-far).toFixed(2);
  margin.textContent = inside ? tr("接收余量 " + diff + " m。", "Inside the limit by " + diff + " m.") :
                               tr("超出接收上限 " + diff + " m。", "Outside the limit by " + diff + " m.");
}

function draw(t) {
  seconds = Math.max(0, Math.min(t, duration - .001));
  graphic.setCurrentTime(seconds);
  current = cues.filter(c => c <= seconds).length - 1;
  let index = current;
  if (dial) {
    const knots = dial[1];
    const end = knots.findIndex(([time]) => time > seconds);
    const [a, startAngle] = knots[end - 1];
    const [b, endAngle] = knots[end];
    const angle = startAngle + (endAngle-startAngle) * (seconds-a) / (b-a);
    angleLabel.textContent = angleLabel.dataset.symbol + " = " + angle.toFixed(3) + "°";
    if (startAngle !== endAngle) index = -1;
    if (stationNotes) stationFeedback(angle, index);
  }
  seek.value = String(seconds);
  seek.style.setProperty("--filled", (100 * seconds / duration) + "%");
  clock.textContent = seconds.toFixed(1) + " / " + duration.toFixed(1) + " s";
  if (selection === index) return;
  selection = index;
  for (const [i, button] of Array.from(steps.children).entries()) {
    if (i === index) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  }
  readout.textContent = index < 0 ? (stationNotes ? tr("偏角调整", "Offset angle") : tr("朝向调整", "Source heading")) : labels[index];
  seek.setAttribute("aria-valuetext", readout.textContent);
}

function tick(now) {
  if (!running || !graphic) return;
  const delta = Math.max(0, (now - last) / 1000);
  last = now;
  const nextTime = seconds + delta * Number(speed.value);
  if (sequence.checked && nextTime >= duration) {
    draw(duration);
    const nextIndex = (chapterOrder.indexOf(chapterKey) + 1) % chapterOrder.length;
    loadChapter(chapterOrder[nextIndex]);
    return;
  }
  draw(nextTime % duration);
  frameId = requestAnimationFrame(tick);
}

function setRunning(active) {
  cancelAnimationFrame(frameId);
  running = active;
  play.classList.toggle("running", running);
  labelControls();
  if (running && graphic && stage.getAttribute("aria-busy") !== "true" && !document.hidden) {
    last = performance.now();
    frameId = requestAnimationFrame(tick);
  }
}

function jump(index) {
  if (!graphic) return;
  const target = (index + cues.length) % cues.length;
  setRunning(false);
  draw(cues[target] + (chapterKey === "localization" ? 1.6 : .6));
}

async function openChapter(key, number) {
  if (!graphics.has(key)) {
    const response = await fetch("motion/" + key + ".svg?v=bi1");
    if (!response.ok) throw new Error("SVG " + response.status);
    const xml = new DOMParser().parseFromString(await response.text(), "image/svg+xml");
    if (xml.documentElement.localName !== "svg" || xml.querySelector("parsererror,script,foreignObject")) {
      throw new Error("Invalid SVG");
    }
    graphics.set(key, xml.documentElement);
  }
  if (number !== requestNumber) return;
  graphic = document.importNode(graphics.get(key), true);
  chapterKey = key;
  const svgTitle = graphic.querySelector("title");
  const titleZh = svgTitle.textContent;
  const plot = graphic.querySelector("#plot");
  dial = plot.dataset.dial ? JSON.parse(plot.dataset.dial) : null;
  angleLabel = graphic.querySelector("#angle");
  stationNotes = null;
  liveNote = null;
  selection = null;
  if (key === "station") {
    stationNotes = Array.from(graphic.querySelectorAll("#info [id^='state-']"));
    for (const g of stationNotes) {
      g.querySelector("animate").remove();
      g.setAttribute("opacity","1");
    }
    liveNote = stationNotes[0].cloneNode(true);
    liveNote.id = "comparison";
    graphic.querySelector("#info").append(liveNote);
  }
  const translateLabels = bindTranslations(graphic);
  translateScene = () => {
    translateLabels();
    graphic.setAttribute("lang", language);
    svgTitle.textContent = tr(titleZh, graphic.dataset.titleEn);
    graphic.setAttribute("aria-label", svgTitle.textContent);
  };
  pointer = null;
  duration = Number(graphic.dataset.duration);
  cues = graphic.dataset.cues.split(" ").map(Number);
  if (!graphic.dataset.labelsEn || graphic.dataset.labelsEn.split("|").length !== cues.length) {
    throw new Error("Missing English cue labels");
  }
  seek.max = String(duration);
  current = -1;
  for (const a of nav) {
    if (a.hash === "#" + key) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  steps.replaceChildren(...cues.map((_, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.addEventListener("click", () => jump(i));
    return b;
  }));
  stage.replaceChildren(graphic);
  graphic.pauseAnimations();
  layout();
  message.hidden = true;
  stage.setAttribute("aria-busy", "false");
  player.querySelector(".controls").hidden = false;
  seconds = running ? 0 : .6;
  labelScene();
  setRunning(running);
}

function loadChapter(key) {
  cancelAnimationFrame(frameId);
  stage.setAttribute("aria-busy", "true");
  sequence.disabled = true;
  const number = ++requestNumber;
  openChapter(key, number).then(() => {
    if (number === requestNumber) sequence.disabled = false;
  }).catch(error => {
    if (number !== requestNumber) return;
    setRunning(false);
    graphic = null;
    message.hidden = false;
    player.querySelector(".controls").hidden = true;
    stage.replaceChildren();
    stage.setAttribute("aria-busy", "false");
    throw error;
  });
}

// 无题号的入口顺序播放四问。带题号的链接循环指定动画。
function openFromLink() {
  const requested = location.hash.slice(1);
  sequence.checked = !chapterOrder.includes(requested);
  loadChapter(sequence.checked ? chapterOrder[0] : requested);
}

sequence.addEventListener("change", () => {
  const url = new URL(location.href);
  url.hash = sequence.checked ? "" : chapterKey;
  history.replaceState(history.state, "", url);
});

play.addEventListener("click", () => setRunning(!running));
document.getElementById("prev").addEventListener("click", () => jump(current - 1));
document.getElementById("next").addEventListener("click", () => jump(current + 1));
document.getElementById("restart").addEventListener("click", () => {
  draw(0);
  setRunning(true);
});
seek.addEventListener("input", () => {
  setRunning(false);
  draw(Number(seek.value));
});
stage.addEventListener("click", event => {
  const choice = event.target.closest("[data-seek]");
  if (choice) jump(Number(choice.dataset.seek));
});
function aim(event) {
  const [[cx,cy], knots] = dial;
  const p = new DOMPoint(event.clientX,event.clientY).matrixTransform(graphic.getScreenCTM().inverse());
  if (Math.hypot(p.x-cx,p.y-cy) < 8) return;
  const raw = Math.atan2(cy-p.y,p.x-cx) * 180/Math.PI;
  const maxAngle = Math.max(...knots.map(v=>v[1]));
  const angle = maxAngle === 360 ? (raw+360)%360 : Math.min(maxAngle,Math.max(0,raw));
  if (angle===0) {
    draw(.6);
    return;
  }
  for(let i=1;i<knots.length;i++){
    const [start,v] = knots[i-1];
    const [end,w] = knots[i];
    if (w>v && angle>=v && angle<=w) {
      const pos = start + (end-start)*(angle-v)/(w-v);
      draw(angle===w && knots[i+1]?.[1]===angle ? end+.1 : pos);
      break;
    }
  }
}
stage.addEventListener("pointerdown", event => {
  if (!dial || event.button!==0 || !event.target.closest("#plot") || !event.isPrimary) return;
  setRunning(false);
  pointer = event.pointerId;
  stage.setPointerCapture(pointer);
  aim(event);
});
stage.addEventListener("pointermove", event => {
  if (pointer===event.pointerId) aim(event);
});
stage.addEventListener("lostpointercapture", () => { pointer=null; });
full.hidden = !document.fullscreenEnabled;
full.addEventListener("click", () => document.fullscreenElement ? document.exitFullscreen() : player.requestFullscreen());
document.addEventListener("fullscreenchange", () => {
  if (document.fullscreenElement) full.before(languageButton);
  else resources.append(languageButton);
  labelControls();
  layout();
});
document.addEventListener("keydown", event => {
  if (!graphic || event.altKey || event.ctrlKey || event.metaKey ||
      event.target.closest("input,select") ||
      (event.code==="Space" && event.target.closest("button,a"))) return;
  if (event.code === "Space") setRunning(!running);
  else if (event.key === "ArrowLeft") jump(current-1);
  else if (event.key === "ArrowRight") jump(current+1);
  else return;
  event.preventDefault();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) cancelAnimationFrame(frameId);
  else setRunning(running);
});
reduced.addEventListener("change", () => { if (reduced.matches) setRunning(false); });
narrow.addEventListener("change", layout);
window.addEventListener("hashchange", openFromLink);
setLanguage(language);
openFromLink();
