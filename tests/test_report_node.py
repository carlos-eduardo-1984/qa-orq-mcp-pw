import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from qa_orchestrator.graphs.manual_run import select_version
from qa_orchestrator.nodes.report import _save_generated_scripts
from qa_orchestrator.versioning import list_generated_versions


class GeneratedScriptsTests(unittest.TestCase):
    def test_saves_scripts_and_manifest_to_generated_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            suite_dir = Path(directory)
            (suite_dir / "AIT-123.spec.ts").write_text(
                "test('case', async () => {});\n",
                encoding="utf-8",
            )
            (suite_dir / "manifest.json").write_text(
                '{"requirements": []}',
                encoding="utf-8",
            )

            generated_dir = Path(_save_generated_scripts(suite_dir))

            self.assertTrue((generated_dir / "AIT-123.spec.ts").exists())
            self.assertTrue((generated_dir / "manifest.json").exists())
            self.assertEqual(
                (generated_dir / "AIT-123.spec.ts").read_text(encoding="utf-8"),
                "test('case', async () => {});\n",
            )

    def test_generated_folder_is_not_nested_when_report_runs_manually(self):
        with tempfile.TemporaryDirectory() as directory:
            generated_dir = Path(directory) / "generated"
            generated_dir.mkdir()
            self.assertEqual(
                _save_generated_scripts(generated_dir),
                str(generated_dir),
            )


class ManualVersionTests(unittest.TestCase):
    def test_lists_only_versions_with_generated_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            suites_dir = Path(directory)
            (suites_dir / "v0.1.0" / "generated").mkdir(parents=True)
            (suites_dir / "v0.2.0").mkdir()
            with patch(
                "qa_orchestrator.versioning.settings",
                SimpleNamespace(suites_dir=suites_dir),
            ):
                self.assertEqual(list_generated_versions(), ["v0.1.0"])

    def test_manual_selects_generated_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            suites_dir = Path(directory)
            with (
                patch(
                    "qa_orchestrator.graphs.manual_run.list_generated_versions",
                    return_value=["v0.1.0"],
                ),
                patch(
                    "qa_orchestrator.graphs.manual_run.settings",
                    SimpleNamespace(suites_dir=suites_dir),
                ),
            ):
                output = select_version({"version": "v0.1.0"})

        self.assertEqual(
            output["suite_dir"],
            str(suites_dir / "v0.0.1" / "generated"),
        )


if __name__ == "__main__":
    unittest.main()
