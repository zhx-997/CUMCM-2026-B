import math
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree

from check_layouts import RADIUS, TARGET, scan_points, second_station, seven_station_bound
from demo_q1 import measurement_series


ART = Path(__file__).resolve().parent / "docs" / "motion"
CHAPTERS = {"coverage": 7, "localization": 6, "station": 5, "directional": 4}


def scene(name):
    return ElementTree.parse(ART / f"{name}.svg").getroot()


def labels(node):
    return [el.text for el in node.findall(".//{*}text") if el.text]


class MotionTests(unittest.TestCase):
    def test_bilingual_graphics(self):
        han = re.compile(r"[\u3400-\u9fff]")
        for name, count in CHAPTERS.items():
            with self.subTest(name=name):
                root = scene(name)
                self.assertRegex(root.get("aria-label"), han)
                self.assertTrue(root.get("data-title-en"))
                self.assertNotRegex(root.get("data-title-en"), han)
                english = root.get("data-labels-en").split("|")
                self.assertEqual(len(english), count)
                self.assertTrue(all(s.strip() and not han.search(s) for s in english))
                for item in root.findall(".//{*}text"):
                    if han.search(item.text or ""):
                        translation = item.get("data-en")
                        self.assertTrue(translation, (name, item.text))
                        self.assertNotRegex(translation, han)
        coverage = " ".join(el.get("data-en", "") for el in scene("coverage").iter())
        self.assertIn(f"{seven_station_bound():.3f} m", coverage)
        self.assertIn("16.41 percentage points", coverage)

    def test_independent_svg_timelines(self):
        for name, length in CHAPTERS.items():
            with self.subTest(name=name):
                root = scene(name)
                duration = float(root.get("data-duration"))
                cues = list(map(float, root.get("data-cues").split()))
                self.assertEqual(len(cues), length)
                self.assertEqual(len(root.get("data-labels").split("|")), length)
                self.assertEqual(cues, sorted(set(cues)))
                self.assertEqual(cues[0], 0)
                self.assertLess(cues[-1], duration)
                animated = 0
                for node in root.iter():
                    tag = node.tag.split("}")[-1]
                    self.assertNotIn(tag, ("script", "foreignObject", "image"))
                    if tag in ("animate", "animateTransform"):
                        animated += 1
                        self.assertEqual(float(node.get("dur").removesuffix("s")), duration)
                        self.assertEqual(node.get("repeatCount"), "indefinite")
                        times = list(map(float, node.get("keyTimes").split(";")))
                        self.assertEqual(len(times), len(node.get("values").split(";")))
                        self.assertEqual(times, sorted(set(times)))
                        self.assertEqual((times[0], times[-1]), (0, 1))
                self.assertGreater(animated, 0)

    def test_seven_station_percentages(self):
        board = scene("coverage")
        values = [float(labels(board.find(f".//*[@id='state-{i}']"))[1]) for i in range(7)]
        self.assertEqual(values[0], round(100*(RADIUS/TARGET)**2, 2))
        self.assertEqual(values[-1], 100)
        self.assertTrue(all(a < b for a, b in zip(values, values[1:])))
        self.assertIn(f"{seven_station_bound():.3f} m", "".join(labels(board)))

    def test_case_c_markers(self):
        board = scene("localization")
        for index, (k, diameter, farthest, radius) in enumerate(measurement_series(1)):
            key = index + int(k >= 3)
            numbers = labels(board.find(f".//*[@id='state-{key}']"))
            self.assertIn(f"{diameter:.2f}", numbers)
            self.assertIn(f"{radius:.2f}", numbers)
            if k == 3:
                mid = labels(board.find(".//*[@id='state-2']"))
                self.assertIn(f"{farthest:.2f}", mid)

    def test_angle_limit(self):
        step, limit, _ = second_station()
        self.assertAlmostEqual(step, 2*RADIUS*math.cos(math.radians(limit+1)))
        self.assertIn(f"{limit:.3f}", labels(scene("station")))

    def test_directional_counts(self):
        root = scene("directional")
        panel = root.find(".//*[@id='info']")
        curve = root.find(".//{*}animateTransform[@type='rotate']")
        times = list(map(float, curve.get("keyTimes").split(";")))
        angles = [-float(v.split()[0]) for v in curve.get("values").split(";")]
        points = [(x-TARGET, y) for x, y in scan_points() if math.hypot(x-TARGET, y) <= RADIUS]
        phases = [node for node in panel.findall("{*}g") if "当前接收站数" in labels(node)]
        for j in range(720):
            time = (j+.5) / 720
            i = next(i for i in range(1, len(times)) if times[i] >= time)
            part = (time-times[i-1]) / (times[i]-times[i-1])
            angle = math.radians(angles[i-1] + part*(angles[i]-angles[i-1]))
            expected = sum(x*math.cos(angle) + y*math.sin(angle) >= -1e-9 for x, y in points)
            active = []
            for phase in phases:
                anim = phase.find("{*}animate")
                index = sum(t <= time for t in map(float, anim.get("keyTimes").split(";"))) - 1
                if anim.get("values").split(";")[index] == "1":
                    active.append(int(labels(phase)[1]))
            self.assertEqual(active, [expected], (time, angle))


if __name__ == "__main__":
    unittest.main()
