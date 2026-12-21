import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from qa_orchestrator.nodes.execute import execute_tests


class ExecuteTestsTests(unittest.TestCase):
    def _run_execute(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                suite_dir = root / "suites" / "v0.1.0"
                suite_dir.mkdir(parents=True)
                script = suite_dir / "AIT-1.spec.ts"
                script.write_text("test('case', async () => {});\n")

                settings = SimpleNamespace(
                    root=root,
                    results_dir=root / "results",
                    suites_dir=root / "suites",
                    base_url="https://example.test",
                    api_url="https://api.example.test",
                    headless="True",
                    playwright_workers="50%",
                )
                metrics = {
                    "total": 2,
                    "pass_rate": 50.0,
                    "status": {"PASS": 1, "FAIL": 1, "SKIP": 0},
                    "tests": [
                        {
                            "key": "AIT-1",
                            "description": "passing",
                            "status": "PASS",
                        },
                        {
                            "key": "AIT-1",
                            "description": "failing",
                            "status": "FAIL",
                        },
                    ],
                }

                def run_playwright(*args, **kwargs):
                    env = kwargs["env"]
                    report = Path(env["PLAYWRIGHT_JSON_OUTPUT_DIR"])
                    report.mkdir(parents=True, exist_ok=True)
                    (report / env["PLAYWRIGHT_JSON_OUTPUT_NAME"]).write_text("{}")
                    return SimpleNamespace(
                        returncode=1,
                        stdout="",
                        stderr="failed",
                    )

                with (
                    patch(
                        "qa_orchestrator.nodes.execute.settings",
                        settings,
                    ),
                    patch(
                        "qa_orchestrator.nodes.execute.playwright_command",
                        return_value=["playwright"],
                    ),
                    patch(
                        "qa_orchestrator.nodes.execute.subprocess.run",
                        side_effect=run_playwright,
                    ),
                    patch(
                        "qa_orchestrator.nodes.execute.compute_metrics",
                        return_value=metrics,
                    ),
                ):
                    output = await execute_tests({
                        "version": "v0.1.0",
                        "suite_dir": str(suite_dir),
                    })

                failure_path = Path(output["run"]["failure_report"])
                failure_report = json.loads(failure_path.read_text())
                return output, failure_report, str(script)

        return asyncio.run(run())

    def test_generates_failure_report_and_current_script_paths(self):
        output, failure_report, script = self._run_execute()

        self.assertEqual(output["playwright_files"], [script])
        self.assertEqual(failure_report["failures"][0]["description"], "failing")
        self.assertEqual(failure_report["status"]["FAIL"], 1)


if __name__ == "__main__":
    unittest.main()
