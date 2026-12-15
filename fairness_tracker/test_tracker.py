import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fairness_tracker.tracker import report


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.export = Path(temp.name, "export.csv")
        self.reasons = Path(temp.name, "reasons.csv")

    def build(self, records, notes):
        for path, header, rows in [
            (self.export, ["paper", "asreview_label"], records),
            (self.reasons, ["paper", "decision", "reason"], notes),
        ]:
            with path.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerows([header, *rows])
        return report(self.export, self.reasons, "paper")

    def test_join_by_string_id(self):
        result = self.build([["01", "1"], ["1", "0.0"], ["z", ""]],
                            [["1", "excluded", "Only speed"], ["01", "included", "Group metric"]])
        self.assertIn("01 | Included | (untitled)\n  Decision time: unavailable\n  Reason: Group metric", result)
        self.assertIn("1 | Excluded | (untitled)\n  Decision time: unavailable\n  Reason: Only speed", result)
        self.assertIn("Unseen: 1", result)

    def test_invalid_joins(self):
        valid = [["a", "1"]]
        note = [["a", "included", "Group metric"]]
        for records, reasons in [
            (valid * 2, note), (valid, note * 2), (valid, []),
            (valid, [["b", "included", "Group metric"]]),
            (valid, [["a", "excluded", "Group metric"]]), (valid, [["a", "included", " "]]),
            ([["a", ""]], note), ([["a", "2"]], note), ([["", ""]], []),
        ]:
            with self.subTest(records=records, reasons=reasons), self.assertRaises(ValueError):
                self.build(records, reasons)
