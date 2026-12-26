# 根据竞赛配图中的参数补写的几何核对程序。只计算检测点布局。
from itertools import product
from math import acos, atan2, cos, degrees, dist, hypot, pi, radians, sin, sqrt, tau


TARGET = 1800
RADIUS = 1000


def second_station():
    # 以首次检测点为原点，首次示向为 x 轴正方向。
    point = (500, 500)
    step = hypot(*point)
    theta = radians(1)
    centres = [(0, 0)] + [(RADIUS * cos(theta), sign * RADIUS * sin(theta))
                          for sign in (-1, 1)]
    limit = degrees(acos(step / (2 * RADIUS)) - theta)
    return step, limit, max(dist(point, c) for c in centres)


def seven_station_bound():
    # 原点和六边形相邻两站围成一个扇区，最不利的角度偏差为 30°。
    ring = 1200
    ca = cos(pi / 6)
    switch = ring / (2 * ca)
    edge = sqrt(TARGET**2 + ring**2 - 2 * TARGET * ring * ca)
    return max(switch, edge)


def scan_points():
    # 采用原图标注的三位小数，非模拟器导出的精确坐标。
    points = [(0.0, 0.0)]
    for sign in (-1, 1):
        points.extend([(sign * 942.164, 0), (0, sign * 942.164)])
    for sx, sy in product((-1, 1), repeat=2):
        for x, y in [(735.319, 735.319), (1801.001, 500.587),
                     (500.587, 1801.001), (1312.175, 1312.175)]:
            points.append((sx * x, sy * y))
    return points


def largest_gap(point, stations):
    # 站点与源重合时方向无定义，保守地只用其余站点做角度检验。
    x, y = point
    angles = sorted(atan2(b - y, a - x) for a, b in stations
                    if 0 < (a - x)**2 + (b - y)**2 <= RADIUS**2)
    if not angles:
        return tau
    return max(b - a for a, b in zip(angles, angles[1:] + [angles[0] + tau]))


def check_grid(step=10):
    """在以原点为格点的正方网格及每隔 0.1° 的圆周点上检查方向覆盖。"""
    stations = scan_points()
    coords = range(-TARGET, TARGET + 1, step)
    grid = [(x, y) for x in coords for y in coords if x*x + y*y <= TARGET**2]
    edge = [(TARGET * cos(radians(i / 10)), TARGET * sin(radians(i / 10)))
            for i in range(3600)]
    for label, points in [("圆内网格（含边界）", grid), ("圆周", edge)]:
        gaps = [largest_gap(p, stations) for p in points]
        failures = sum(gap > pi + 1e-12 for gap in gaps)
        print(f"{label}  {len(points)} 点   最大方位空隙 {degrees(max(gaps)):.4f}°"
              f"   空隙超过 180° 的点数 {failures}")


if __name__ == "__main__":
    step, limit, farthest = second_station()
    print(f"问题二   步长 {step:.3f} m   偏角上限 {limit:.3f}°"
          f"   到三个圆心的最大距离 {farthest:.3f} m")
    print(f"问题三   七站最坏最近距离 {seven_station_bound():.3f} m")
    points = scan_points()
    inside = sum(hypot(*p) <= TARGET for p in points)
    print(f"问题四   域内 {inside} 站   域外 {len(points) - inside} 站")
    check_grid()
