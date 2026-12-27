import math
import unittest

from check_layouts import TARGET, largest_gap, scan_points, second_station, seven_station_bound
from demo_q1 import measurement_series, msA, msB, msC, region
from q1_geometry import (
    diameter_circle_check, dist, intersection_region, min_enclosing_circle,
    polygon_diameter, wedge_clip,
)


class GeometryTests(unittest.TestCase):
    def test_two_bearings(self):
        poly = intersection_region(msA)
        d, pair = polygon_diameter(poly)
        self.assertEqual(len(poly), 4)
        self.assertAlmostEqual(d, 70.5844, places=4)
        self.assertTrue(diameter_circle_check(poly, d, pair)[2])
        self.assertAlmostEqual(min_enclosing_circle(poly)[1], d / 2)

    def test_counterexample(self):
        for error, expected in [(1.01, 56.8647), (1.0, 56.1446)]:
            with self.subTest(error=error):
                poly = region(msB, error)
                d, pair = polygon_diameter(poly)
                _, r, covered, farthest = diameter_circle_check(poly, d, pair)
                self.assertAlmostEqual(d, expected, places=4)
                self.assertFalse(covered)
                self.assertGreater(farthest, r)
                center, radius = min_enclosing_circle(poly)
                self.assertGreater(radius, r)
                self.assertLessEqual(radius, d / math.sqrt(3))
                self.assertTrue(all(dist(p, center) <= radius + 1e-9 for p in poly))

    def test_five_bearings(self):
        sizes = [polygon_diameter(intersection_region(msC[:k]))[0] for k in range(1, 6)]
        self.assertEqual([round(d, 2) for d in sizes], [3001.18, 55.89, 33.37, 23.14, 20.17])

    def test_three_bearing_clearance(self):
        for error, expected in [(1.0, 17.1165), (1.01, 17.4834)]:
            with self.subTest(error=error):
                rows = list(measurement_series(error))
                self.assertEqual([k for k, *_ in rows], [1, 2, 3, 4, 5])
                self.assertGreater(rows[1][3], 20)
                _, d, farthest, radius = rows[2]
                self.assertLess(d, 40)
                self.assertGreater(farthest, 20)
                self.assertAlmostEqual(radius, expected, places=4)
                self.assertLess(radius, 19.5)
        _, d, farthest, radius = list(measurement_series(1.0))[2]
        self.assertEqual([round(x, 2) for x in (d, farthest, radius)], [32.67, 21.52, 17.12])

    def test_wraparound(self):
        base = intersection_region([])
        first = wedge_clip(base, (0, 0), -0.1)
        second = wedge_clip(base, (0, 0), 359.9)
        self.assertEqual(len(first), len(second))
        for a, b in zip(first, second):
            self.assertLess(dist(a, b), 1e-8)

    def test_impossible_bearings(self):
        poly = intersection_region([((1, 0), 0), ((-1, 0), 180)])
        self.assertEqual(poly, [])
        with self.assertRaises(ValueError):
            polygon_diameter(poly)
        with self.assertRaises(ValueError):
            min_enclosing_circle(poly)

    def test_equilateral_triangle(self):
        poly = [(0, 0), (2, 0), (1, math.sqrt(3))]
        d, pair = polygon_diameter(poly)
        self.assertFalse(diameter_circle_check(poly, d, pair)[2])
        self.assertAlmostEqual(min_enclosing_circle(poly)[1], 2 / math.sqrt(3))


class LayoutTests(unittest.TestCase):
    def test_second_station(self):
        length, limit, farthest = second_station()
        self.assertAlmostEqual(length, 707.107, places=3)
        self.assertAlmostEqual(limit, 68.295, places=3)
        self.assertLess(farthest, 1000)

    def test_seven_stations(self):
        self.assertAlmostEqual(seven_station_bound(), 968.902, places=3)

    def test_east_facing_source(self):
        source = (TARGET, 0)
        visible = {p for p in scan_points() if p[0] >= TARGET and math.dist(source, p) <= 1000}
        self.assertEqual(visible, {(1801.001, -500.587), (1801.001, 500.587)})
        for station in visible:
            self.assertAlmostEqual(math.dist(source, station), 500.59, places=2)

    def test_directional_scan(self):
        stations = scan_points()
        self.assertEqual(len(set(stations)), 21)
        self.assertEqual(sum(math.hypot(*p) <= TARGET for p in stations), 9)
        for i in range(3600):
            angle = math.radians(i / 10)
            point = (TARGET * math.cos(angle), TARGET * math.sin(angle))
            self.assertLessEqual(largest_gap(point, stations), math.pi + 1e-12)


if __name__ == "__main__":
    unittest.main()
