import math
from itertools import combinations

# 第一问历史程序在赛题规定的 1° 上加了 0.01° 的读数余量。
ERROR_DEG = 1.01


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def clip(poly, a, b, c):
    """以半平面 a*x + b*y <= c 裁剪按边界顺序排列的凸多边形。"""
    out = []
    if not poly:
        return out
    for p, q in zip(poly, poly[1:] + poly[:1]):
        fp = a * p[0] + b * p[1] - c
        fq = a * q[0] + b * q[1] - c
        inside_p = fp <= 1e-9
        inside_q = fq <= 1e-9
        if inside_p:
            out.append(p)
        if inside_p != inside_q:
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]),
                        p[1] + t * (q[1] - p[1])))
    clean = []
    for p in out:
        if not any(dist(p, q) < 1e-7 for q in clean):
            clean.append(p)
    return clean


def wedge_clip(poly, position, bearing_deg, error_deg=ERROR_DEG):
    """一次测量限定两个半平面。角度从正东逆时针计量。"""
    x, y = position
    lo = math.radians(bearing_deg - error_deg)
    hi = math.radians(bearing_deg + error_deg)

    # 保留下界射线左侧、上界射线右侧的公共部分。
    a, b = math.sin(lo), -math.cos(lo)
    poly = clip(poly, a, b, a * x + b * y)
    a, b = -math.sin(hi), math.cos(hi)
    poly = clip(poly, a, b, a * x + b * y)
    return poly


def intersection_region(measurements, prior_box=1800.0):
    """逐次裁剪目标圆域的外接正方形，返回定位多边形顶点。"""
    poly = [(-prior_box, -prior_box), (prior_box, -prior_box),
            (prior_box, prior_box), (-prior_box, prior_box)]
    for position, bearing in measurements:
        poly = wedge_clip(poly, position, bearing)
    return poly


def polygon_diameter(poly):
    """枚举顶点对，返回最大距离和对应端点。"""
    if not poly:
        raise ValueError("定位区域为空：请检查误差界或测量数据是否矛盾。")
    best_d, best_pair = 0.0, (poly[0], poly[0])
    for p, q in combinations(poly, 2):
        d = dist(p, q)
        if d > best_d:
            best_d, best_pair = d, (p, q)
    return best_d, best_pair


def min_enclosing_circle(poly):
    """枚举由一至三个顶点确定的候选圆心，取覆盖整个区域的最小半径。"""
    if not poly:
        raise ValueError("定位区域为空。")
    best = (None, float("inf"))

    def consider(c):
        nonlocal best
        r = max(dist(c, p) for p in poly)
        if r < best[1]:
            best = (c, r)

    for p in poly:
        consider(p)
    for p, q in combinations(poly, 2):
        consider(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
    for p, q, s in combinations(poly, 3):
        ax, ay = q[0] - p[0], q[1] - p[1]
        bx, by = s[0] - p[0], s[1] - p[1]
        det = 2 * (ax * by - ay * bx)
        if abs(det) < 1e-10:
            continue
        aa, bb = ax * ax + ay * ay, bx * bx + by * by
        consider((p[0] + (aa * by - bb * ay) / det,
                  p[1] + (ax * bb - bx * aa) / det))
    return best


def diameter_circle_check(poly, d, pair):
    """检验以最远点对为直径的圆是否包含所有顶点。"""
    p, q = pair
    center = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    r = d / 2
    farthest = max(dist(center, v) for v in poly)
    return center, r, farthest <= r + 1e-9, farthest
