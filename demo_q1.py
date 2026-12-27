import argparse
import math

from q1_geometry import (
    ERROR_DEG, diameter_circle_check, intersection_region, min_enclosing_circle,
    polygon_diameter, wedge_clip,
)


# 2026 年 9 月 10 日演示程序中的检测点和示向度。
msA = [((-500.0, 0.0), 60.0), ((500.0, 0.0), 120.0)]
msB = [((-997.5, -1116.7), 36.537),
       ((1122.7, -1230.1), 137.133),
       ((-28.2, 963.0), -84.753)]
G = (300.0, 200.0)
base_pts = []
for k in range(5):
    th = math.radians(k * 72)
    base_pts.append((G[0] + 900 * math.cos(th), G[1] + 900 * math.sin(th)))
noises = [0.6, -0.8, 0.3, -0.5, 0.9]
msC = []
for S, nz in zip(base_pts, noises):
    true_b = math.degrees(math.atan2(G[1] - S[1], G[0] - S[0]))
    msC.append((S, true_b + nz))


def region(measurements, error):
    if error == ERROR_DEG:
        return intersection_region(measurements)
    poly = intersection_region([])
    for point, bearing in measurements:
        poly = wedge_clip(poly, point, bearing, error_deg=error)
    return poly


def describe(label, poly):
    d, pair = polygon_diameter(poly)
    _, r, covered, farthest = diameter_circle_check(poly, d, pair)
    center, r_min = min_enclosing_circle(poly)
    print(f"案例 {label}   直径 {d:.4f} m   直径圆半径 {r:.4f} m")
    print("顶点 " + "  ".join(f"({x:.2f}, {y:.2f})" for x, y in poly))
    print(f"最远顶点距直径中点 {farthest:.4f} m   全部覆盖 {covered}")
    print(f"最小覆盖圆圆心 ({center[0]:.4f}, {center[1]:.4f})   半径 {r_min:.4f} m")


def measurement_series(error):
    """案例 C 每次测量后的直径、中点最远距离和最小覆盖半径，单位为米。"""
    for k in range(1, len(msC) + 1):
        poly = region(msC[:k], error)
        d, pair = polygon_diameter(poly)
        farthest = diameter_circle_check(poly, d, pair)[3]
        radius = min_enclosing_circle(poly)[1]
        yield k, d, farthest, radius


def main():
    parser = argparse.ArgumentParser(description="第一问的三组交会定位案例")
    parser.add_argument("--error", type=float, choices=(1.0, ERROR_DEG), default=ERROR_DEG,
                        help="角度误差上限，单位为度。默认沿用原程序的 1.01")
    parser.add_argument("--plot", action="store_true", help="用 XeLaTeX 和 TikZ 输出三张 SVG")
    args = parser.parse_args()
    print(f"示向度误差界 ±{args.error}°")
    polygons = {"A": region(msA, args.error), "B": region(msB, args.error)}
    for name, poly in polygons.items():
        describe(name, poly)
    rows = list(measurement_series(args.error))
    print("案例 C   次数   直径 (m)   中点至最远顶点 (m)   最小覆盖半径 (m)")
    for k, d, farthest, radius in rows:
        print(f"         {k:4d}   {d:8.2f}   {farthest:17.2f}   {radius:15.2f}")
    if args.plot:
        from render_figures import export_cases
        export_cases(polygons, rows, args.error)


if __name__ == "__main__":
    main()
