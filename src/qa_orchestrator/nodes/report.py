"""Node 6: create the Playwright metrics HTML report."""
import asyncio
import json
import shutil
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..config import settings
from ..reporting.metrics import compute_metrics
from ..state import PipelineState


def _save_generated_scripts(suite_dir: Path) -> str:
    if suite_dir.name == "generated":
        return str(suite_dir)
    generated_dir = suite_dir / "generated"
    generated_dir.mkdir(parents=True, exist_ok=True)

    for stale in generated_dir.glob("*.spec.ts"):
        stale.unlink()
    for source in suite_dir.glob("*.spec.ts"):
        shutil.copy2(source, generated_dir / source.name)

    manifest = suite_dir / "manifest.json"
    generated_manifest = generated_dir / manifest.name
    if manifest.exists():
        shutil.copy2(manifest, generated_manifest)
    elif generated_manifest.exists():
        generated_manifest.unlink()
    return str(generated_dir)


async def build_metrics_report(state: PipelineState) -> PipelineState:
    report_json = state.get("run", {}).get("output_json")
    if not report_json or not await asyncio.to_thread(Path(report_json).exists):
        return {
            "errors": state.get("errors", [])
            + ["Missing Playwright JSON report: HTML report was not generated"]
        }

    version = state["version"]
    suite_dir = Path(state.get("suite_dir", settings.suites_dir / version))
    manifest = suite_dir / "manifest.json"
    summaries = {}
    if await asyncio.to_thread(manifest.exists):
        manifest_text = await asyncio.to_thread(manifest.read_text)
        summaries = {
            r["key"]: r["summary"]
            for r in json.loads(manifest_text)["requirements"]
        }

    metrics = state.get("metrics")
    if not metrics:
        metrics = await asyncio.to_thread(compute_metrics, report_json, summaries)
    env = Environment(
        loader=FileSystemLoader(Path(__file__).parent.parent / "reporting"),
        autoescape=select_autoescape(["html", "j2"]),
    )
    html = env.get_template("template.html.j2").render(
        m=metrics,
        version=version,
        project=settings.jira_project,
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    out = settings.reports_dir / version
    await asyncio.to_thread(out.mkdir, parents=True, exist_ok=True)
    report = out / "report.html"
    await asyncio.to_thread(report.write_text, html, encoding="utf-8")
    await asyncio.to_thread(
        (out / "metrics.json").write_text,
        json.dumps(metrics, ensure_ascii=False, indent=2),
    )
    generated_dir = await asyncio.to_thread(_save_generated_scripts, suite_dir)
    return {
        "metrics": metrics,
        "report_path": str(report),
        "generated_dir": generated_dir,
    }


async def success_message(state: PipelineState) -> PipelineState:
    message = "Tests created successfully."
    print(message)
    return {"success_message": message}


# Backward compatibility.
build_report = build_metrics_report
