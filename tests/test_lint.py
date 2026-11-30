import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import slop_lint as s  # noqa: E402

LISTINGS = ROOT / "examples" / "listings"


def read(name):
    return (LISTINGS / name).read_text(encoding="utf-8")


class LintTest(unittest.TestCase):
    def test_generic_copy_is_flagged(self):
        metrics, flags = s.analyse(read("generic.txt"))
        self.assertGreaterEqual(metrics["filler_hits"], 3)
        self.assertEqual(metrics["specifics"], 0)
        self.assertTrue(any("concrete details" in f for f in flags))

    def test_specific_copy_is_not_flagged(self):
        metrics, flags = s.analyse(read("specific.txt"))
        self.assertEqual(flags, [])
        self.assertGreater(metrics["specifics_per_100"], 5)

    def test_polished_but_specific_copy_is_not_flagged(self):
        self.assertEqual(s.analyse(read("assisted.txt"))[1], [])

    def test_near_duplicates_are_found(self):
        self.assertGreater(s.similarity(read("generic.txt"), read("duplicate.txt")), 0.5)

    def test_distinct_listings_are_not_duplicates(self):
        self.assertLess(s.similarity(read("specific.txt"), read("assisted.txt")), 0.1)

    def test_repetition_is_detected(self):
        _, flags = s.analyse("fresh pasta every day " * 20)
        self.assertIn("repetitive phrasing", flags)

    def test_empty_text_does_not_crash(self):
        self.assertEqual(s.analyse("")[0]["words"], 0)


if __name__ == "__main__":
    unittest.main()
