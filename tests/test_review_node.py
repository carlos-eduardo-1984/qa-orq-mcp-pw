import asyncio
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from qa_orchestrator.nodes.review import (
    ReviewResult,
    _preservation_error,
    review_scripts,
)


class ReviewScriptsTests(unittest.TestCase):
    def test_review_returns_pass_rate_without_interrupting(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                suite_dir = Path(directory)
                playwright_file = suite_dir / "AIT-123.spec.ts"
                playwright_file.write_text("test('case', async () => {});\n")

                llm = MagicMock()
                llm.with_structured_output.return_value = object()
                result = ReviewResult(
                    corrections=[],
                    explanation="No correction required.",
                )
                original_resolve = Path.resolve

                def get_llm_in_thread(*args, **kwargs):
                    self.assertIsNot(threading.current_thread(), threading.main_thread())
                    return llm

                def resolve_in_thread(path):
                    self.assertIsNot(threading.current_thread(), threading.main_thread())
                    return original_resolve(path)

                with (
                    patch(
                        "qa_orchestrator.nodes.review.get_llm",
                        side_effect=get_llm_in_thread,
                    ),
                    patch(
                        "qa_orchestrator.nodes.review.ainvoke_with_retry",
                        new=AsyncMock(return_value=result),
                    ),
                    patch.object(
                        Path,
                        "resolve",
                        autospec=True,
                        side_effect=resolve_in_thread,
                    ),
                ):
                    return await review_scripts({
                        "suite_dir": str(suite_dir),
                        "playwright_files": [str(playwright_file)],
                        "metrics": {
                            "pass_rate": 87.5,
                            "tests": [],
                        },
                    })

        output = asyncio.run(run())

        self.assertEqual(output["review"]["pass_rate"], 87.5)
        self.assertTrue(output["review"]["attempted"])
        self.assertEqual(output["review"]["attempts"], 1)

    def test_uses_failure_report_for_failing_tests(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                suite_dir = Path(directory)
                playwright_file = suite_dir / "AIT-123.spec.ts"
                playwright_file.write_text(
                    'test("failing", async () => {});\n'
                )

                llm = MagicMock()
                llm.with_structured_output.return_value = object()
                result = ReviewResult(
                    corrections=[],
                    explanation="No correction required.",
                )
                invoke = AsyncMock(return_value=result)

                with (
                    patch(
                        "qa_orchestrator.nodes.review.get_llm",
                        return_value=llm,
                    ),
                    patch(
                        "qa_orchestrator.nodes.review.ainvoke_with_retry",
                        new=invoke,
                    ),
                ):
                    await review_scripts({
                        "suite_dir": str(suite_dir),
                        "playwright_files": [str(playwright_file)],
                        "metrics": {
                            "pass_rate": 100.0,
                            "tests": [
                                {
                                    "key": "AIT-123",
                                    "description": "stale passing test",
                                    "status": "PASS",
                                }
                            ],
                        },
                        "failure_report": {
                            "pass_rate": 50.0,
                            "failures": [
                                {
                                    "key": "AIT-123",
                                    "description": "failure from report",
                                    "status": "FAIL",
                                    "message": "actual failure",
                                }
                            ],
                            "tests": [],
                        },
                    })

                return invoke.await_args.args[1][1][1]

        prompt = asyncio.run(run())

        self.assertIn("Current pass rate: 50.0%", prompt)
        self.assertIn("failure from report", prompt)
        self.assertNotIn("stale passing test", prompt)

    def test_only_reviews_scripts_from_current_suite(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                suite_dir = root / "current"
                stale_dir = root / "stale"
                suite_dir.mkdir()
                stale_dir.mkdir()
                current_file = suite_dir / "AIT-123.spec.ts"
                stale_file = stale_dir / "AIT-123.spec.ts"
                current_file.write_text('test("current", async () => {});\n')
                stale_file.write_text('test("stale", async () => {});\n')

                llm = MagicMock()
                llm.with_structured_output.return_value = object()
                invoke = AsyncMock(
                    return_value=ReviewResult(
                        corrections=[],
                        explanation="No correction required.",
                    )
                )

                with (
                    patch(
                        "qa_orchestrator.nodes.review.get_llm",
                        return_value=llm,
                    ),
                    patch(
                        "qa_orchestrator.nodes.review.ainvoke_with_retry",
                        new=invoke,
                    ),
                ):
                    await review_scripts({
                        "suite_dir": str(suite_dir),
                        "playwright_files": [
                            str(stale_file),
                            str(current_file),
                        ],
                        "metrics": {"pass_rate": 50.0, "tests": []},
                        "failure_report": {
                            "failures": [
                                {
                                    "key": "AIT-123",
                                    "description": "failing",
                                    "status": "FAIL",
                                }
                            ],
                            "tests": [],
                        },
                    })

                return invoke.await_args.args[1][1][1]

        prompt = asyncio.run(run())

        self.assertIn('test("current"', prompt)
        self.assertNotIn('test("stale"', prompt)

    def test_rejects_correction_that_changes_passing_test(self):
        original = (
            'test("passing", async () => { expect(true).toBe(true); });\n'
            'test("failing", async () => { expect(false).toBe(true); });\n'
        )
        corrected = (
            'test("passing", async () => { expect(false).toBe(true); });\n'
            'test("failing", async () => { expect(true).toBe(true); });\n'
        )

        error = _preservation_error(
            original,
            corrected,
            [{"description": "passing", "status": "PASS"}],
        )

        self.assertEqual(error, "Correction changed passing test: passing")


if __name__ == "__main__":
    unittest.main()
