import json
from math import atan2, cos, degrees, dist, log10, pi, radians, sin
from pathlib import Path
from xml.etree import ElementTree

import drawsvg as svg
from shapely import LineString, Point, Polygon

from check_layouts import RADIUS, TARGET, largest_gap, scan_points, second_station, seven_station_bound
from demo_q1 import msC, region
from q1_geometry import min_enclosing_circle, polygon_diameter, wedge_clip


OUT = Path(__file__).resolve().parent / "docs" / "motion"
INK, DARK, SOFT = "#172734", "#354b5c", "#586d78"
RED = "#b72a26"
BLUE, ICE = "#285974", "#e3eff3"
GRID, RULE, WHITE = "#e9edf0", "#ccd6dc", "#ffffff"
SERIF = "'Times New Roman','STSong','Songti SC',SimSun,'Noto Serif CJK SC',serif"
SANS = "'Segoe UI','PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif"
NUM = "'Times New Roman','Liberation Serif',serif"


def add(parent, node):
    parent.append(node)
    return node


def group(parent, **kw):
    return add(parent, svg.Group(**kw))


def text(parent, x, y, label, size=20, color=INK, anchor="start", font=SANS, **kw):
    # 图内的两种语言共用几何对象和时间轴。独立 SVG 默认显示中文。
    if isinstance(label, tuple):
        label, kw["data_en"] = label
    return add(parent, svg.Text(str(label), size, x, y, fill=color,
                               font_family=font, text_anchor=anchor, **kw))


def line(parent, a, b, color=INK, width=1.5, **kw):
    return add(parent, svg.Line(*a, *b, stroke=color, stroke_width=width, **kw))


def dot(parent, p, r=4, fill=INK, stroke="none", width=1.5, **kw):
    return add(parent, svg.Circle(*p, r, fill=fill, stroke=stroke, stroke_width=width, **kw))


def box(parent, x, y, w, h, fill, **kw):
    return add(parent, svg.Rectangle(x, y, w, h, fill=fill, **kw))


def path(parent, points, color=INK, width=1.5, fill="none", closed=False, **kw):
    coords = [round(u, 4) for point in points for u in point]
    return add(parent, svg.Lines(*coords, close=closed, stroke=color, stroke_width=width,
                                  stroke_linejoin="round", fill=fill, **kw))


def polar(center, radius, angle):
    return center[0] + radius * cos(radians(angle)), center[1] - radius * sin(radians(angle))


def position(p):
    return " ".join(f"{v:.4f}" for v in p)


def arc(parent, center, radius, start, end, color, width, **kw):
    return add(parent, svg.Arc(*center, radius, -start, -end, cw=False,
                               fill="none", stroke=color, stroke_width=width, **kw))


class Scene:
    """同一份 SVG 可在 README 中独立播放，也可由演示页控制时间。"""

    def __init__(self, key, num, title, duration, cues, labels):
        self.key, self.duration = key, duration
        self.cues = cues
        if len(labels) != len(cues) or sorted(set(cues)) != cues or cues[-1] >= duration:
            raise ValueError("时间点和标签必须一一对应")
        zh_labels, en_labels = zip(*labels, strict=True)
        self.svg = svg.Drawing(1120, 548, role="img", aria_label=title[0], data_title_en=title[1],
                               data_duration=duration, data_cues=" ".join(map(str, cues)),
                               data_labels="|".join(zh_labels), data_labels_en="|".join(en_labels),
                               font_family=SANS, id_prefix=key)
        add(self.svg, svg.Title(title[0]))
        box(self.svg, 0, 0, 1120, 548, WHITE, id="paper")
        line(self.svg, (584, 36), (584, 512), RULE, 1.2, id="divide")
        self.map = group(self.svg, id="plot")
        box(self.map, 0, 0, 584, 548, "transparent")
        self.panel = group(self.svg, id="info", transform="translate(626 0)")
        header = group(self.panel, id="caption")
        line(header, (0, 51), (32, 51), RED, 3)
        part = "一二三四".index(num) + 1
        text(header, 45, 57, (f"问题{num}    /    {key.upper()}", f"PROBLEM {part}    /    {key.upper()}"),
             16, RED, font_weight=600,
             letter_spacing=1.5)
        text(header, 0, 111, title, 36, INK, font=SERIF, font_weight=700)
        line(self.panel, (0, 242), (451, 242), RULE, 1)
        line(self.panel, (0, 386), (451, 386), RULE, 1)

    def animate(self, node, prop, pairs, discrete=False):
        """时间单位为秒，所有对象共享一条时间轴。"""
        if not pairs or pairs[0][0] != 0 or any(a[0] >= b[0] for a, b in zip(pairs, pairs[1:])):
            raise ValueError((prop, pairs))
        if pairs[-1][0] < self.duration:
            pairs = [*pairs, (self.duration, pairs[-1][1])]
        if pairs[-1][0] != self.duration:
            raise ValueError("动画时间越界")
        times = ";".join(f"{t/self.duration:.8f}" for t, _ in pairs)
        values = ";".join(str(v) for _, v in pairs)
        options = dict(keyTimes=times, repeatCount="indefinite",
                       calcMode="discrete" if discrete else "linear")
        if prop in ("translate", "rotate"):
            node.append_anim(svg.AnimateTransform(prop, f"{self.duration}s", values, **options))
        else:
            node.append_anim(svg.Animate(prop, f"{self.duration}s", values, **options))

    def phase(self, parent, start, end=None, *, name=None):
        end = self.duration if end is None else end
        g = group(parent, opacity=1 if end == self.duration else 0, id=name)
        frames = [(0, 1 if start == 0 else 0)]
        if start:
            frames.append((start, 1))
        if end < self.duration:
            frames.append((end, 0))
        self.animate(g, "opacity", frames, True)
        return g

    def show(self, parent, start, end=None, duration=.32):
        g = group(parent, opacity=1 if end is None else 0)
        keys = [(0, 0 if start else 1)]
        if start:
            keys += [(start, 0), (start+duration, 1)]
        if end is not None:
            keys += [(end-duration, 1), (end, 0)]
        self.animate(g, "opacity", keys)
        return g

    def metric(self, parent, x, label, value, unit, color=INK, size=48):
        text(parent, x, 163, label, 18, SOFT)
        text(parent, x, 218, value, size, color, font=NUM)
        unit_x = x + sum(.25 if c in ". " else .5 for c in str(value))*size + 10
        text(parent, unit_x, 217, unit, 23, color, font=SERIF)

    def annotation(self, parent, title, line1, line2):
        text(parent, 0, 424, title, 21, INK, font_weight=600)
        text(parent, 0, 462, line1, 19, DARK)
        text(parent, 0, 494, line2, 19, DARK)

    def dial(self, center, knots, label):
        self.map.args["data-dial"] = json.dumps([center, knots], separators=(",", ":"))
        text(self.map, 538, 73 if self.key == "station" else 58, "", 20, RED,
             "end", NUM, id="angle", data_symbol=label)

    def save(self):
        OUT.mkdir(exist_ok=True, parents=True)
        target = OUT / (self.key + ".svg")
        content = self.svg.as_svg(skip_js=True, header="")
        ElementTree.fromstring(content)
        with target.open("w", encoding="utf8", newline="\n") as f:
            f.write(content)
        print(target.name, target.stat().st_size, "bytes")


def compass(parent, x=48, y=61):
    path(parent, [(x-5, y+4), (x, y-14), (x+5, y+4), (x, y)], INK, 1.1, INK, True)
    text(parent, x, y-19, "N", 16, INK, "middle", NUM)


def scale_bar(parent, x, y, length, caption):
    line(parent, (x, y), (x+length, y), INK, 1.7)
    for dx in (0, length):
        line(parent, (x+dx, y-5), (x+dx, y+3), INK, 1.7)
    text(parent, x+length/2, y-11, caption, 17, INK, "middle", NUM)


def coverage_data():
    stations = [(0.0, 0.0)] + [polar((0, 0), 1200, -60*i) for i in range(6)]
    target = Point(0, 0).buffer(TARGET, quad_segs=1024)
    union = Polygon()
    fractions = []
    for station in stations:
        union = union.union(Point(station).buffer(RADIUS, quad_segs=1024))
        fractions.append(100 * union.intersection(target).area / target.area)
    return stations, fractions


def coverage():
    stations, fractions = coverage_data()
    starts = [0, 1.7, 3.4, 5.1, 6.8, 8.5, 10.2]
    scene = Scene("coverage", "三", ("全向源七站巡测", "Seven-station coverage"), 14.4, starts,
                  [("圆心站", "Center"), ("第一站", "S1"), ("第二站", "S2"), ("第三站", "S3"),
                   ("第四站", "S4"), ("第五站", "S5"), ("第六站", "S6")])
    chart, panel = scene.map, scene.panel
    origin, scale = (289, 270), .123
    locations = [(289+x*scale, 270-y*scale) for x, y in stations]
    compass(chart)
    scale_bar(chart, 36, 516, 500*scale, "500 m")
    boundary = svg.ClipPath()
    dot(boundary, origin, TARGET*scale)
    dot(chart, origin, TARGET*scale, "#f8fafb")
    fill = group(chart, clip_path=boundary)
    for pos, start in zip(locations, starts):
        disk = scene.show(fill, start, duration=.18)
        dot(disk, pos, RADIUS*scale, "#deebef")
    grid = group(chart, clip_path=boundary)
    for step in range(-2, 3):
        x, y = origin[0]+600*step*scale, origin[1]+600*step*scale
        line(grid, (x, 35), (x, 506), "#c6d4d9", .75)
        line(grid, (55, y), (522, y), "#c6d4d9", .75)
    for i, (pos, t) in enumerate(zip(locations, starts)):
        rim = scene.show(grid, t)
        dot(rim, pos, RADIUS*scale, "none", BLUE, 1.2, stroke_opacity=.43)
        start = t+.02
        perimeter = 2*pi*(RADIUS*scale-1)
        wave = dot(grid, pos, RADIUS*scale-1, "none", BLUE, 2.0,
                   stroke_dasharray=f"{perimeter:.4f}", opacity=0)
        scene.animate(wave, "stroke-dashoffset", [(0, perimeter), (start, perimeter), (start+.89, 0)])
        scene.animate(wave, "opacity", [(0, 0), (start, 0), (start+.05, 1), (start+.86, 1), (start+1.24, 0)])
    dot(chart, origin, TARGET*scale, "none", INK, 2.2)
    path(chart, locations[1:], DARK, 1.35, closed=True, stroke_dasharray="6 6")
    # 所有相邻站点距离均为 1200 m，站间匀速移动，停站后计入覆盖。
    route = [(0, position(origin))]
    for i in range(1, 7):
        a, b, t = locations[i-1], locations[i], starts[i]
        route += [(t-.93, position(a)), (t, position(b))]
        segment = line(chart, a, b, RED, 2.8, stroke_dasharray="147.6 147.6")
        scene.animate(segment, "stroke-dashoffset", [(0, 147.6), (t-.93, 147.6), (t, 0)])
    for i, (pos, start) in enumerate(zip(locations, starts)):
        dot(chart, pos, 6.1, WHITE, DARK, 1.8)
        dot(scene.phase(chart, start), pos, 5.9, INK, WHITE, 1)
        label = polar(pos, 25, (i-1)*60) if i else (pos[0]-17, pos[1]-19)
        text(chart, label[0], label[1]+6, f"S{i}", 18, INK, "middle", NUM,
             font_style="italic", stroke="#edf4f6", stroke_width=3, paint_order="stroke")
    rover = group(chart, transform="translate(" + position(locations[-1]) + ")")
    dot(rover, (0, 0), 10, WHITE, RED, 2)
    dot(rover, (0, 0), 5.3, RED)
    scene.animate(rover, "translate", route)
    g = polar(origin, TARGET*scale, 30)
    last = scene.show(chart, 10.6)
    path(last, [locations[1], g, locations[2]], RED, 2.05, stroke_dasharray="6 4")
    dot(last, g, 5.6, WHITE, RED, 2.6)
    text(last, g[0]+12, g[1]-9, "G", 23, RED, font=NUM, font_style="italic")
    text(chart, 545, 515, "R = 1800 m", 19, SOFT, "end", NUM)
    text(panel, 0, 277, ("各站累计覆盖率", "Cumulative coverage by station"), 17, SOFT)
    for i, (start, pct) in enumerate(zip(starts, fractions)):
        end = starts[i+1] if i < 6 else scene.duration
        state = scene.phase(panel, start, end, name=f"state-{i}")
        scene.metric(state, 0, ("已覆盖面积占比", "Area covered"), f"{pct:.2f}", "%", RED)
        scene.metric(state, 256, ("已测站点", "Stations visited"), i+1, "/ 7")
        if i == 0:
            scene.annotation(state, ("圆心站 S0", "Center station S0"),
                             ("按最小有效接收半径 1000 m 计算，", "With a minimum range of 1000 m, S0 covers"),
                             ("首站覆盖目标圆域中心的圆形区域。", "the central disk of the search area."))
        elif i < 6:
            gain = pct-fractions[i-1]
            scene.annotation(state, (f"外圈站 S{i}    新增 {gain:.2f} 个百分点",
                                     f"S{i} adds {gain:.2f} percentage points"),
                             ("浅蓝色为已测各站接收圆盘的并集，", "Blue shows coverage inside the search area."),
                             ("重叠部分只计一次，圆域外面积不计入。", "Overlapping regions count only once."))
        else:
            bound = seven_station_bound()
            scene.annotation(state, ("全域覆盖", "Full coverage"),
                             (f"最不利位置 G 距最近一站 {bound:.3f} m，",
                              f"At G, the nearest station is {bound:.3f} m away,"),
                             ("仍小于全向源的最小有效接收半径。", "within range even in the worst case."))
        x = 32+i*64
        box(panel, x-16, 294, 32, 54, "#ecf0f2")
        bar = box(panel, x-16, 348-54*pct/100, 32, 54*pct/100, BLUE)
        if start:
            scene.animate(bar, "opacity", [(0, 0), (start, 1)], True)
        box(scene.phase(panel, start, end), x-16, 348-54*pct/100, 32, 54*pct/100, RED)
        text(panel, x, 372, f"S{i}", 17, SOFT, "middle", NUM, font_style="italic")
        box(panel, x-27, 284, 54, 94, "transparent", data_seek=i)
        dot(chart, locations[i], 19, "transparent", data_seek=i)
    scene.save()


def localization():
    # 固定视窗仅用来裁剪显示区域。所有距离均由完整多边形计算。
    times = [0, 2.25, 4.65, 7.7, 11.2, 13.6]
    states = [(1, False), (2, False), (3, True), (3, False), (4, False), (5, False)]
    scene = Scene("localization", "一", ("交会定位与光学覆盖", "Bearing triangulation"), 17.5, times,
                  [("第一次", "Bearing 1"), ("第二次", "Bearing 2"), ("最长边中点", "Midpoint"),
                   ("最小覆盖圆", "Enclosing circle"), ("第四次", "Bearing 4"), ("第五次", "Bearing 5")])
    chart, panel = scene.map, scene.panel
    scale = 4.52

    def project(point):
        return 294+scale*(point[0]-290), 267-scale*(point[1]-195)

    frame = [(240, 145), (340, 145), (340, 245), (240, 245)]
    visible = Polygon(frame)
    text(chart, 68, 27, ("案例 C    /    定位区域局部放大", "Case C    /    Feasible region, enlarged"), 17, DARK)
    text(chart, 520, 27, "ε = ±1°", 19, INK, "end", NUM)
    box(chart, 68, 41, 452, 452, "#fafbfb")
    for v in range(240, 341, 10):
        x, _ = project((v, 0))
        line(chart, (x, 41), (x, 493), GRID, 1)
        if v % 20 == 0:
            text(chart, x, 516, v, 17, DARK, "middle", NUM)
    for v in range(150, 241, 10):
        _, y = project((0, v))
        line(chart, (68, y), (520, y), GRID, 1)
        if v % 20 == 0:
            text(chart, 58, y+6, v, 17, DARK, "end", NUM)
    text(chart, 292, 540, "x  (m)", 17, DARK, "middle", NUM)
    text(chart, 24, 268, "y  (m)", 17, DARK, "middle", NUM, transform="rotate(-90 24 268)")
    for j, (k, use_midpoint) in enumerate(states):
        stop = times[j+1] if j+1 < len(times) else scene.duration
        step = scene.phase(chart, times[j], stop)
        state = scene.phase(panel, times[j], stop, name=f"state-{j}")
        poly = region(msC[:k], 1.0)
        diameter, pair = polygon_diameter(poly)
        center, radius = min_enclosing_circle(poly)
        midpoint = tuple((a+b)/2 for a, b in zip(*pair))
        focus = midpoint if use_midpoint else center
        far = max(poly, key=lambda v: dist(focus, v))
        distance = dist(focus, far)
        for station, bearing in msC[:k]:
            wedge = wedge_clip(frame, station, bearing, 1)
            path(step, [project(v) for v in wedge], "#b2c3cf", 1.05, "#e5eef3", True,
                 fill_opacity=.4)
        cropped = visible.intersection(Polygon(poly))
        path(step, [project(v) for v in cropped.exterior.coords], BLUE, 2, "#87b2c6", True,
             fill_opacity=.64)
        start = times[j]
        if j != 3:
            station, angle = msC[k-1]
            ray = LineString([station, polar(station, 1800, -angle)]).intersection(visible)
            a, b = map(project, ray.coords)
            length = dist(a, b)
            sweep = line(step, a, b, BLUE, 2, stroke_dasharray=f"{length} {length}", opacity=0)
            scene.animate(sweep, "stroke-dashoffset", [(0, length), (start+.02, length), (start+.75, 0)])
            scene.animate(sweep, "opacity", [(0, 0), (start+.1, .9), (start+.82, .9), (start+1.5, 0)])
            tracer = group(step, opacity=0)
            dot(tracer, (0, 0), 5, BLUE, WHITE)
            scene.animate(tracer, "translate", [(0, position(a)), (start+.02, position(a)),
                                                (start+.75, position(b))])
            scene.animate(tracer, "opacity", [(0, 0), (start+.1, 1), (start+.68, 1), (start+.76, 0)])
        if k > 1:
            for vertex in poly:
                dot(step, project(vertex), 3.7, INK)
            p = project(focus)
            lens = group(step)
            if use_midpoint:
                dest = project(center)
                scene.animate(lens, "translate", [(0, "0 0"), (stop-.85, "0 0"),
                                                   (stop, position((dest[0]-p[0], dest[1]-p[1])))])
            disk = dot(lens, p, 20*scale, "none", RED, 2.15, stroke_dasharray="7 4")
            scene.animate(disk, "stroke-dashoffset", [(0, 0), (start, 0), (stop, -44)])
            pointer = line(step, p, project(far), RED, 2.1)
            if use_midpoint:
                for axis, coord in enumerate(("x1", "y1")):
                    scene.animate(pointer, coord, [(0, p[axis]), (stop-.85, p[axis]), (stop, dest[axis])])
            dot(step, project(far), 4.8, RED, WHITE, 1)
            dot(lens, p, 5.6, WHITE, RED, 2.4)
            text(step, p[0]-13, p[1]+18, "M" if use_midpoint else "Q", 21, INK,
                 "middle", NUM, font_style="italic", paint_order="stroke", stroke=WHITE, stroke_width=3)
            label = ("最长边中点 M", "Longest edge midpoint M") if use_midpoint else (
                "最小覆盖圆圆心 Q", "Enclosing circle center Q")
            box(step, 80, 53, 422, 32, WHITE, fill_opacity=.94)
            text(step, 91, 76, label, 17, DARK)
            line(step, (330, 70), (361, 70), RED, 2, stroke_dasharray="6 4")
            text(step, 370, 76, ("20 m 探测范围", "20 m range"), 17, DARK)
        else:
            text(step, 94, 80, ("首次测量的 ±1° 可行带", "First bearing with ±1° uncertainty"), 18, BLUE)
        if k == 1:
            scene.annotation(state, ("第一次测向", "Bearing 1"),
                             ("浅蓝色为测向误差允许的区域。", "Blue marks the feasible region, shown in part."),
                             ("图中仅显示局部，距离按完整区域计算。", "Distances use the entire region."))
        elif k == 2:
            scene.annotation(state, ("第二次测向", "Bearing 2"),
                             ("两次测量确定一个四边形。", "The two bearings define a quadrilateral."),
                             ("最小覆盖半径仍大于 20 m，需补测。", "The minimum enclosing radius exceeds 20 m."))
        elif use_midpoint:
            scene.annotation(state, ("第三次测向 · 最长边中点", "Bearing 3 · Longest edge midpoint"),
                             ("区域直径已小于 40 m，但中点 M 至", "The diameter is below 40 m, but one vertex"),
                             ("最远顶点仍超过 20 m，无法保证覆盖。", "is still more than 20 m from midpoint M."))
        elif k == 3:
            scene.annotation(state, ("第三次测向 · 最小覆盖圆", "Bearing 3 · Smallest enclosing circle"),
                             ("保持观测数据不变，将清除点改为 Q。", "Move to Q using the same three bearings."),
                             ("三个顶点均落入 20 m 探测范围。", "All three vertices are now within 20 m."))
        else:
            scene.annotation(state, (f"第{['四','五'][k-4]}次测向 · 误差分析", f"Bearing {k} · Position uncertainty"),
                             ("追加观测用于比较定位精度。", "Extra bearings refine the location estimate."),
                             ("本例第三次测向后已满足光学定位条件。", "Three bearings suffice for optical detection."))
        scene.metric(state, 0, ("区域直径", "Region diameter"), f"{diameter:.2f}", "m", size=45)
        scene.metric(state, 246, ("中点至最远顶点", "Farthest vertex from M") if use_midpoint
                     else ("最小覆盖半径", "Min. enclosing radius"),
                     f"{distance:.2f}", "m", RED, 45)
    box(chart, 68, 41, 452, 452, "none", stroke=INK, stroke_width=1.25)
    text(panel, 0, 271, ("最小覆盖半径（对数刻度）", "Minimum enclosing radius (log scale)"), 17, SOFT)
    y = lambda v: 350 - 63*log10(v/10)/log10(160)
    line(panel, (12, y(20)), (438, y(20)), RED, 1.2, stroke_dasharray="5 4")
    text(panel, 450, y(20)-6, "20 m", 16, RED, "end", NUM)
    points = [(21+i*90, y(min_enclosing_circle(region(msC[:i+1], 1.0))[1])) for i in range(5)]
    path(panel, points, RULE, 1.5)
    for i, p in enumerate(points):
        text(panel, p[0], 375, str(i+1), 18, DARK, "middle", NUM)
        dot(panel, p, 3.8, WHITE, SOFT)
        idx = [0, 1, 2, 4, 5][i]
        phase = scene.phase(panel, times[idx])
        if i > 0:
            line(phase, points[i-1], p, BLUE, 2.4)
        dot(phase, p, 4.8, BLUE)
        next_time = times[[1,2,4,5][i]] if i < 4 else None
        dot(scene.phase(panel, times[idx], next_time), p, 7, RED, WHITE, 1.3)
        dot(panel, p, 19, "transparent", data_seek=idx)
    text(panel, 448, 375, ("次", "Count"), 15, SOFT, "end")
    scene.save()


def station():
    step, limit, _ = second_station()
    phases = [0, 3.6, 7.3, 10.65, 14.15]
    scene = Scene("station", "二", ("第二站的偏角约束", "Second station placement"), 17.6, phases,
                  [("正向", "Forward"), ("等分量", "Equal offsets"), ("临界偏角", "Limit"),
                   ("越界", "Beyond limit"), ("选定位置", "Selected point")])
    chart, panel = scene.map, scene.panel
    base, scale = (204, 264), .167
    radius = RADIUS*scale
    centers = [base, polar(base, radius, 1), polar(base, radius, -1)]
    region_disk = Point(*centers[0]).buffer(radius, quad_segs=256)
    for c in centers[1:]:
        region_disk = region_disk.intersection(Point(*c).buffer(radius, quad_segs=256))
    path(chart, list(region_disk.exterior.coords)[::4], "none", 0, ICE, True)
    for c in centers:
        dot(chart, c, radius, "none", "#abb9c0", 1.3)
    path(chart, list(region_disk.exterior.coords)[::4], BLUE, 1.9, "none", True)
    line(chart, (22, 264), (554, 264), SOFT, 1)
    line(chart, (204, 466), (204, 58), SOFT, 1)
    text(chart, 213, 64, "b", 22, DARK, font=NUM, font_style="italic")
    text(chart, 556, 270, "a", 22, DARK, font=NUM, font_style="italic")
    for c in centers[1:]:
        dot(chart, c, 2.5, INK)
    text(chart, 379, 291, "C±", 20, INK, font=NUM, font_style="italic")
    rr = step*scale
    arc(chart, base, rr, -limit, limit, RED, 2.4, stroke_dasharray="7 5")
    for angle in (-limit, limit):
        tip = polar(base, rr, angle)
        line(chart, base, tip, SOFT, 1, stroke_dasharray="4 6")
        dot(chart, tip, 4, WHITE, RED, 2)
    mid = polar(base, rr, 45)
    path(chart, [(mid[0], base[1]), mid, (base[0], mid[1])], BLUE, 1, stroke_dasharray="4 4")
    path(chart, [mid, (366, 158), (379, 158)], SOFT, 1)
    dot(chart, mid, 4, WHITE, INK, 1.5)
    text(chart, 385, 164, "P (500, 500)", 18, INK, font=NUM,
         stroke=WHITE, stroke_width=4, paint_order="stroke")
    text(chart, 178, 290, "S", 22, INK, font=NUM, font_style="italic")
    text(chart, 38, 41, ("三圆盘交集", "Intersection of three disks"), 18, BLUE)
    text(chart, 534, 49, "R = 1000 m", 20, SOFT, "end", NUM)
    scale_bar(chart, 46, 513, .5*radius, "500 m")
    box(chart, 228, 494, 19, 14, ICE, stroke=BLUE, stroke_width=1)
    text(chart, 260, 508, ("可选区域", "Feasible set"), 17, DARK)
    line(chart, (368, 501), (402, 501), RED, 2.2, stroke_dasharray="6 3")
    text(chart, 414, 508, ("定步长候选弧", "Fixed-step arc"), 17, DARK)
    knots = [(0, 0), (1.4, 0), (3.6, 45), (5.7, 45), (7.3, limit),
             (9.25, limit), (10.65, 80), (12.45, 80), (14.15, 45), (17.6, 45)]
    scene.dial(base, knots, "φ")
    vector = group(chart, transform=f"rotate(-45 {position(base)})")
    line(vector, base, (base[0]+rr, base[1]), RED, 2.8)
    dot(vector, (base[0]+rr, base[1]), 11, WHITE, RED, 2)
    dot(vector, (base[0]+rr, base[1]), 5, RED)
    scene.animate(vector, "rotate", [(t, f"{-angle} {position(base)}") for t, angle in knots])
    dot(chart, base, 5, INK)
    scene.metric(panel, 0, ("直线步长", "Step length"), f"{step:.3f}", "m", size=44)
    scene.metric(panel, 246, ("允许偏角上限", "Max. offset angle"), f"{limit:.3f}", "°", RED, 44)
    text(panel, 0, 280, ("移动偏角 φ", "Offset angle φ"), 18, SOFT)

    def along(angle):
        return 14 + angle/80*423

    box(panel, 14, 308, 423, 11, "#f6e5e4")
    box(panel, 14, 308, along(limit)-14, 11, "#aec6d0")
    for i, angle in enumerate([0, 45, limit, 80]):
        x = along(angle)
        line(panel, (x, 300), (x, 329), DARK, 1.25)
        text(panel, x, 357, f"{angle:g}°" if i != 2 else "68.3°", 18, INK, "middle", NUM)
        box(panel, x-15, 294, 30, 76, "transparent", data_seek=i)
    cursor = group(panel, transform=f"translate({along(45)} 0)")
    dot(cursor, (0, 313.5), 9, RED, WHITE, 2)
    scene.animate(cursor, "translate", [(t, f"{along(a)} 0") for t, a in knots])
    for i, (heading, top, bottom) in enumerate([
        (("固定步长，比较移动方向", "Fixed step, variable heading"),
         ("首站 S 测得示向沿 a 轴正向。", "The bearing at S defines the positive a-axis."),
         ("移动偏角决定第二站能否保持接收。", "The offset determines whether reception holds.")),
        (("等分量方案 · 45°", "Equal offsets · 45°"),
         ("前向、横向各偏移 500 m。", "Move 500 m forward and 500 m sideways."),
         ("第二站位于三个圆盘的公共区域内。", "The new station lies inside all three disks.")),
        (("临界位置 · 68.295°", "Limiting angle · 68.295°"),
         ("在最不利的测向误差下，第二站到", "At the worst bearing error, the limiting source"),
         ("远端候选源的距离恰好为 1000 m。", "is exactly 1000 m from the second station.")),
        (("超出保证接收的范围", "Reception no longer guaranteed"),
         ("偏角为 80° 时，存在首站能接收、", "At 80°, a source detected at the first station"),
         ("第二站无法接收的全向源位置。", "may be out of range at the second.")),
        (("选用 45° 偏角", "Selected angle · 45°"),
         ("返回等分量点 P。两处正东候选源", "At P, the bearings to the two possible sources"),
         ("在第二站的方位角相差 27.35°。", "due east of S differ by 27.35°.")),
    ]):
        end = phases[i+1] if i+1 < len(phases) else scene.duration
        g = scene.phase(panel, phases[i], end, name=f"state-{i}")
        scene.annotation(g, heading, top, bottom)
    scene.save()


def directional_intervals(knots, bearings):
    """按半圆边界与测站方位相交的时刻分段，含端点处的停留。"""
    breaks = {t for t, _ in knots}
    for (t0, a0), (t1, a1) in zip(knots, knots[1:]):
        for bearing in bearings:
            for edge in ((bearing-90) % 360, (bearing+90) % 360):
                if a0 < edge < a1:
                    breaks.add(t0+(edge-a0)/(a1-a0)*(t1-t0))
    times = sorted(breaks)
    steps = []
    for start, end in zip(times, times[1:]):
        t = (start+end)/2
        (t0, a0), (t1, a1) = next(pair for pair in zip(knots, knots[1:])
                                    if pair[0][0] <= t <= pair[1][0])
        angle = a0 + (a1-a0)*(t-t0)/(t1-t0)
        received = tuple(abs((bearing-angle+180) % 360-180) <= 90 for bearing in bearings)
        if steps and steps[-1][2] == received:
            steps[-1] = (steps[-1][0], end, received)
        else:
            steps.append((start, end, received))
    return steps


def directional():
    scene = Scene("directional", "四", ("定向源的接收范围", "Directional coverage"), 18, [0, 4.5, 9, 13.5],
                  [("向东", "East"), ("向北", "North"), ("向西", "West"), ("向南", "South")])
    chart, panel = scene.map, scene.panel
    source = (TARGET, 0)
    close = sorted((p for p in scan_points() if 0 < dist(p, source) <= RADIUS),
                   key=lambda p: degrees(atan2(p[1], p[0]-TARGET)) % 360)
    bearings = [degrees(atan2(y, x-TARGET)) % 360 for x, y in close]
    center, scale = (287, 269), .208
    locations = [(center[0]+(x-TARGET)*scale, center[1]-y*scale) for x, y in close]
    names = (("北侧站", "North station"), ("西侧站", "West station"), ("南侧站", "South station"))
    knots = [(0, 0), (1.55, 0), (4.5, 90), (6.05, 90), (9, 180),
             (10.55, 180), (13.5, 270), (15.05, 270), (18, 360)]
    scene.dial(center, knots, "θ")
    clip = svg.ClipPath()
    box(clip, 23, 40, 530, 456, INK)
    ground = group(chart, clip_path=clip)
    dot(ground, (center[0]-TARGET*scale, center[1]), TARGET*scale, "#f5f7f8", SOFT, 1.3,
        stroke_dasharray="5 5")
    text(chart, 26, 27, ("目标圆域东端    /    局部", "Eastern boundary · Detail"), 17, DARK)
    text(chart, 541, 27, "G (1800, 0)", 19, INK, "end", NUM)
    dot(chart, center, RADIUS*scale, "none", RULE, 1.4)
    for angle, caption in [(0, ("东", "E")), (90, ("北", "N")), (180, ("西", "W")), (270, ("南", "S"))]:
        x, y = polar(center, 232, angle)
        text(chart, x, y+6, caption, 16, SOFT, "middle")
    for a in range(0, 360, 5):
        line(chart, polar(center, 208, a), polar(center, 218 if a % 45 == 0 else 212, a), SOFT, 1)
    sweep = group(chart)
    add(sweep, svg.Path(d="M287,61 A208,208 0 0 1 287,477 Z", fill="#bed9e2", fill_opacity=.61,
                        stroke=BLUE, stroke_width=1.7))
    line(sweep, center, polar(center, 191, 0), RED, 2.6)
    path(sweep, [(center[0]+190, 262), (center[0]+203, 269), (center[0]+190, 276)],
         RED, 1.3, RED, True)
    scene.animate(sweep, "rotate", [(t, f"{-angle} {position(center)}") for t, angle in knots])
    # 接收站需同时满足 1000 m 距离约束与定向源的发射方向约束。
    for i, p in enumerate(locations):
        line(chart, center, p, DARK, 1.1, stroke_dasharray="4 5")
        dot(chart, p, 7, WHITE, INK, 1.7)
        x, y = [(306, 151), (124, 247), (306, 398)][i]
        text(chart, x, y, names[i], 18, INK, stroke=WHITE, stroke_width=4, paint_order="stroke")
        xx = 70+156*i
        text(panel, xx, 321, names[i], 18, INK, "middle")
        text(panel, xx, 357, f"{dist(source,close[i]):.2f} m", 21, DARK, "middle", NUM)
    for start, end, active in directional_intervals(knots, bearings):
        stations = scene.phase(chart, start, end)
        status = scene.phase(panel, start, end)
        scene.metric(status, 0, ("当前接收站数", "Receiving stations"), sum(active), "/ 3", RED)
        for i, yes in enumerate(active):
            px = 70+156*i
            dot(status, (px, 283), 6.4, RED if yes else WHITE, RED if yes else SOFT, 1.8)
            if yes:
                pos = locations[i]
                line(stations, center, pos, RED, 2.1, stroke_dasharray="6 5")
                dot(stations, pos, 8.8, WHITE, RED, 2)
                dot(stations, pos, 5.2, RED)
    dot(chart, center, 6.7, INK, WHITE, 1.5)
    text(chart, 302, 255, "G", 22, INK, font=NUM, font_style="italic",
         stroke=WHITE, stroke_width=4, paint_order="stroke")
    scale_bar(chart, 38, 521, 500*scale, "500 m")
    box(chart, 184, 515, 20, 14, "#bed9e2", stroke=BLUE, stroke_width=1)
    text(chart, 215, 529, ("发射侧", "Emission sector"), 17, DARK)
    dot(chart, (367, 523), 6, RED)
    text(chart, 383, 529, ("接收站", "Receiving station"), 17, DARK)
    scene.metric(panel, 229, ("最大方位空隙", "Largest angular gap"),
                 f"{degrees(largest_gap(source,scan_points())):.4f}", "°", INK, 44)
    scene.annotation(panel, ("发射方向连续旋转", "Rotating the emission sector"),
                     ("蓝色半圆表示半径 1000 m 的发射范围。", "The blue semicircle has a radius of 1000 m."),
                     ("此处任一朝向都至少覆盖一个检测点。", "At G, every heading reaches at least one station."))
    scene.save()


if __name__ == "__main__":
    coverage()
    localization()
    station()
    directional()
