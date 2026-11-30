import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import calibrate as c  # noqa: E402


def level(views, orders, reports=0, nad=0, listings=10):
    return dict(listings=listings, views=views, orders=orders, reports=reports, nad=nad)


class CalibrateTest(unittest.TestCase):
    def test_z_test_matches_hand_calculation(self):
        diff, p = c.z_test(100, 1000, 130, 1000)
        self.assertAlmostEqual(diff, 0.03)
        self.assertAlmostEqual(p, 0.0355, places=3)

    def test_identical_levels_show_no_harm(self):
        levels = {0: level(10000, 400, 5, 8), 1: level(10000, 400, 5, 8)}
        results = c.assess(levels)
        self.assertEqual(results[1]["worse_on"], [])
        self.assertEqual(c.highest_acceptable(results), 1)

    def test_harm_is_detected_and_stops_the_search(self):
        levels = {0: level(10000, 400, 5, 8), 1: level(10000, 400, 6, 8),
                  2: level(10000, 250, 60, 40), 3: level(10000, 400, 5, 8)}
        results = c.assess(levels)
        self.assertIn("conversion", results[2]["worse_on"])
        self.assertIn("not-as-described", results[2]["worse_on"])
        self.assertEqual(c.highest_acceptable(results), 1)  # level 3 looks fine but follows a harmful level

    def test_thin_data_is_never_judged(self):
        levels = {0: level(10000, 400), 1: level(200, 5)}
        results = c.assess(levels)
        self.assertFalse(results[1]["enough_data"])
        self.assertEqual(results[1]["worse_on"], [])
        self.assertEqual(c.highest_acceptable(results), 0)

    def test_segments_are_separate(self):
        rows = [{"region": "A", "category": "x"}, {"region": "B", "category": "x"}, {"region": "A", "category": "y"}]
        self.assertEqual(sorted(c.split_by(rows, ["region"])), ["region=A", "region=B"])
        self.assertEqual(len(c.split_by(rows, ["region", "category"])), 3)
        self.assertEqual(list(c.split_by(rows, [])), ["all listings"])

    def test_unknown_segment_column_is_an_error(self):
        with self.assertRaises(KeyError):
            c.split_by([{"region": "A"}], ["country"])

    def test_example_data_shows_tolerance_differs_by_segment(self):
        import csv
        with open(ROOT / "examples" / "feedback.csv", newline="") as handle:
            rows = list(csv.DictReader(handle))
        tops = {}
        for name, segment in c.split_by(rows, ["region", "category"]).items():
            results = c.assess(c.summarise(segment))
            tops[name] = c.highest_acceptable(results)
        self.assertEqual(tops["region=R1 / category=prints"], 3)
        self.assertEqual(tops["region=R3 / category=menus"], 0)
        self.assertGreater(tops["region=R1 / category=prints"], tops["region=R1 / category=menus"])


if __name__ == "__main__":
    unittest.main()
