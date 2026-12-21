import unittest

from qa_orchestrator.graphs.full_pipeline import _after_check
from qa_orchestrator.graphs.manual_run import _after_run as manual_after_run
from qa_orchestrator.nodes.execute import check_pass_rate


class ReviewLoopRoutingTests(unittest.TestCase):
    def test_non_100_percent_routes_to_review_after_any_attempt(self):
        metrics = {
            "total": 2,
            "status": {"PASS": 1, "FAIL": 1, "SKIP": 0},
        }
        state = {
            "metrics": metrics,
            "review": {"attempted": True, "attempts": 3},
        }

        self.assertEqual(
            _after_check(check_pass_rate(state)),
            "review_scripts",
        )
        self.assertEqual(manual_after_run(state), "review_scripts")

    def test_100_percent_routes_to_report(self):
        metrics = {
            "total": 2,
            "status": {"PASS": 2, "FAIL": 0, "SKIP": 0},
        }

        self.assertEqual(
            _after_check(check_pass_rate({"metrics": metrics})),
            "build_metrics_report",
        )
        self.assertEqual(manual_after_run({"metrics": metrics}), "build_report")

    def test_missing_metrics_routes_to_review(self):
        self.assertEqual(
            _after_check(check_pass_rate({})),
            "review_scripts",
        )
        self.assertEqual(manual_after_run({}), "stop_on_failure")

    def test_check_pass_rate_uses_failure_report(self):
        state = {
            "metrics": {
                "total": 2,
                "status": {"PASS": 2, "FAIL": 0, "SKIP": 0},
                "pass_rate": 100.0,
            },
            "failure_report": {
                "total": 2,
                "status": {"PASS": 1, "FAIL": 1, "SKIP": 0},
                "pass_rate": 50.0,
            },
        }

        self.assertEqual(
            check_pass_rate(state),
            {"pass_100": False, "pass_rate": 50.0},
        )


if __name__ == "__main__":
    unittest.main()
