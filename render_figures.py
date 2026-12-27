import csv
import math
import subprocess
from pathlib import Path
from xml.etree import ElementTree

import pymupdf

from q1_geometry import diameter_circle_check, min_enclosing_circle, polygon_diameter


ROOT = Path(__file__).resolve().parent
TEX = ROOT / "tex"
WORK = ROOT / ".work"
BUILD = WORK / "latex"
FIGURES = ("flow", "q1_geometry", "q2_safe_region", "q2_U_phi", "q3_v10", "q4_21points")
PAGES = ("overview", "localization", "second-station", "coverage", "directional")


def compile_tex(name, passes=1):
    BUILD.mkdir(parents=True, exist_ok=True)
    for _ in range(passes):
        subprocess.run(
            ["xelatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
             "-file-line-error", f"-output-directory={BUILD}", name + ".tex"],
            cwd=TEX, check=True,
        )
    log = (BUILD / f"{name}.log").read_text(encoding="utf-8", errors="replace")
    for message in ("Missing character:", "Overfull", "undefined references", "LaTeX Font Warning:"):
        if message in log:
            raise ValueError(f"{name}.log: {message}")
    return BUILD / f"{name}.pdf"


def export_pages(source, names, directory):
    directory.mkdir(parents=True, exist_ok=True)
    vectors = {}
    with pymupdf.open(source) as pages:
        if len(pages) != len(names):
            raise ValueError("图集页数与导出文件名数量不一致")
        for page, name in zip(pages, names):
            if page.get_images() or not page.get_drawings():
                raise ValueError(f"{name}: 页面含位图或无绘图对象")
            # 显式绘制纸面，确保 SVG 在深色主题中仍以白底显示。
            page.draw_rect(page.rect, color=None, fill=(1, 1, 1), width=0, overlay=False)
            scale = 1120 / page.rect.width
            svg = page.get_svg_image(matrix=pymupdf.Matrix(scale, scale), text_as_path=True)
            root = ElementTree.fromstring(svg)
            ids = {node.get("id") for node in root.iter() if node.get("id")}
            for node in root.iter():
                if node.tag.split("}")[-1] in {"image", "script", "metadata", "foreignObject"}:
                    raise ValueError(f"{name}: 图中含外部内容")
                for key, value in node.attrib.items():
                    if key.endswith("href") and (not value.startswith("#") or value[1:] not in ids):
                        raise ValueError(f"{name}: 图形引用不完整")
            vectors[name] = svg
    for name, svg in vectors.items():
        out = directory / f"{name}.svg"
        with out.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(svg)
        print(out.relative_to(ROOT))


def table(name, header, rows):
    with (BUILD / f"{name}.csv").open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def export_cases(polygons, rows, error):
    """将程序实算的多边形与圆周坐标交给 PGFPlots，图形模板保持不变。"""
    BUILD.mkdir(parents=True, exist_ok=True)
    summary = []
    for label in ("A", "B"):
        poly = polygons[label]
        d, pair = polygon_diameter(poly)
        mid, r, _, farthest = diameter_circle_check(poly, d, pair)
        center, radius = min_enclosing_circle(poly)
        summary.append((error, d, r, farthest, radius))
        table(label + "-points", ("x", "y"), poly)
        table(label + "-segment", ("x", "y"), pair)
        arcs = []
        for i in range(361):
            a = math.radians(i)
            u, v = math.cos(a), math.sin(a)
            arcs.append((mid[0] + r * u, mid[1] + r * v,
                         center[0] + radius * u, center[1] + radius * v))
        table(label + "-circles", ("mx", "my", "qx", "qy"), arcs)
    table("AB", ("error", "d", "half", "far", "radius"), summary)
    table("C", ("k", "d", "far", "radius"), rows)
    export_pages(compile_tex("cases"), ("case_A", "case_B", "case_C"), WORK)


def main():
    book = compile_tex("figures")
    report = compile_tex("report", passes=2)
    export_pages(report, PAGES, TEX / "preview")
    export_pages(book, FIGURES, ROOT / "figures")


if __name__ == "__main__":
    main()
