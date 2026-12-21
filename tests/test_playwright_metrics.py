import json
import tempfile
import unittest
from pathlib import Path

from qa_orchestrator.reporting.metrics import compute_metrics


class PlaywrightMetricsTests(unittest.TestCase):
    def test_converts_json_report_to_test_and_requirement_metrics(self):
        report = {
            "suites": [
                {
                    "title": "AIT-123",
                    "specs": [
                        {
                            "title": "validates the field",
                            "tests": [
                                {
                                    "projectName": "chromium",
                                    "results": [
                                        {
                                            "status": "passed",
                                            "duration": 1250,
                                            "startTime": "2026-12-21T08:00:00Z",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            metrics = compute_metrics(str(path), {"AIT-123": "Validate field"})

        self.assertEqual(metrics["total"], 1)
        self.assertEqual(metrics["status"]["PASS"], 1)
        self.assertEqual(metrics["pass_rate"], 100.0)
        self.assertEqual(metrics["tests"][0]["key"], "AIT-123")
        self.assertEqual(metrics["tests"][0]["description"], "validates the field")
        self.assertEqual(metrics["tests"][0]["seconds"], 1.25)
        self.assertEqual(metrics["requirements"][0]["summary"], "Validate field")


if __name__ == "__main__":
    unittest.main()
