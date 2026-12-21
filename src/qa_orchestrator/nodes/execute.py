"""Node 4: execute Playwright tests and calculate the pass rate."""
import asyncio
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from ..config import settings
from ..playwright_cli import command as playwright_command
from ..reporting.metrics import compute_metrics
from ..state import PipelineState


def is_100_percent(metrics: dict[str, Any] | None) -> bool:
    if not metrics:
        return False
    status = metrics.get("status", {})
    return bool(metrics.get("total")) and status.get("PASS") == metrics["total"] and (
        status.get("FAIL", 0) == 0 and status.get("SKIP", 0) == 0
    )


def build_failure_report(
    metrics: dict[str, Any],
    *,
    version: str,
    suite_dir: Path,
    output_json: Path,
) -> dict[str, Any]:
    tests = metrics.get("tests", [])
    return {
        "version": version,
        "suite_dir": str(suite_dir),
        "output_json": str(output_json),
        "total": metrics.get("total", 0),
        "pass_rate": metrics.get("pass_rate", 0.0),
        "status": metrics.get("status", {}),
        "tests": tests,
        "failures": [test for test in tests if test.get("status") != "PASS"],
    }


async def execute_tests(state: PipelineState) -> PipelineState:
    version = state["version"]
    suite_dir = Path(state.get("suite_dir") or settings.suites_dir / version)
    outdir = settings.results_dir / version / datetime.now().strftime("%Y%m%d-%H%M%S")
    await asyncio.to_thread(outdir.mkdir, parents=True, exist_ok=True)
    json_report = outdir / "playwright-report.json"

    env = os.environ.copy()
    env.update(
        {
            "BASE_URL": settings.base_url,
            "API_URL": settings.api_url,
            "HEADLESS": settings.headless,
            "PLAYWRIGHT_JSON_OUTPUT_DIR": str(outdir),
            "PLAYWRIGHT_JSON_OUTPUT_NAME": json_report.name,
        }
    )
    try:
        suite_arg = suite_dir.relative_to(settings.root).as_posix()
    except ValueError:
        suite_arg = str(suite_dir)
    cmd = playwright_command(
        "test",
        suite_arg,
        "--reporter=json",
        "--output",
        str(outdir / "artifacts"),
        "--workers",
        settings.playwright_workers,
    )
    proc = await asyncio.to_thread(
        subprocess.run,
        cmd,
        cwd=settings.root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    errors = list(state.get("errors", []))
    if not await asyncio.to_thread(json_report.exists):
        errors.append("Playwright did not generate a JSON report:\n" + (proc.stdout + proc.stderr)[-1500:])
        return {
            "suite_dir": str(suite_dir),
            "run": {
                "outdir": str(outdir),
                "output_json": str(json_report),
                "returncode": proc.returncode,
                "log_tail": (proc.stdout + proc.stderr)[-1500:],
            },
            "errors": errors,
        }

    manifest = suite_dir / "manifest.json"
    summaries = {}
    if await asyncio.to_thread(manifest.exists):
        manifest_text = await asyncio.to_thread(manifest.read_text)
        summaries = {
            r["key"]: r["summary"]
            for r in json.loads(manifest_text)["requirements"]
        }
    metrics = await asyncio.to_thread(compute_metrics, str(json_report), summaries)
    failure_report = build_failure_report(
        metrics,
        version=version,
        suite_dir=suite_dir,
        output_json=json_report,
    )
    failure_report_path = outdir / "failure-report.json"
    await asyncio.to_thread(
        failure_report_path.write_text,
        json.dumps(failure_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    playwright_files = sorted(
        str(path)
        for path in suite_dir.glob("*.spec.ts")
        if path.is_file()
    )
    return {
        "suite_dir": str(suite_dir),
        "playwright_files": playwright_files,
        "run": {
            "outdir": str(outdir),
            "output_json": str(json_report),
            "failure_report": str(failure_report_path),
            "returncode": proc.returncode,
            "log_tail": (proc.stdout + proc.stderr)[-1500:],
        },
        "metrics": metrics,
        "failure_report": failure_report,
        "errors": errors,
    }


def check_pass_rate(state: PipelineState) -> PipelineState:
    report = state.get("failure_report") or state.get("metrics")
    return {
        "pass_100": is_100_percent(report),
        "pass_rate": report.get("pass_rate", 0.0) if report else 0.0,
    }


# Backward compatibility for the manual flow.
run_tests = execute_tests
