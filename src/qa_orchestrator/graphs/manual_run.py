"""Manual flow: select version -> execute -> report -> optional deploy."""
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from qa_orchestrator.config import settings
from qa_orchestrator.nodes.deploy import deploy_github
from qa_orchestrator.nodes.execute import is_100_percent, run_tests
from qa_orchestrator.nodes.report import build_report
from qa_orchestrator.nodes.review import review_scripts, stop_on_failure
from qa_orchestrator.state import PipelineState
from qa_orchestrator.versioning import list_generated_versions


def select_version(state: PipelineState) -> PipelineState:
    versions = list_generated_versions()
    if not versions:
        raise RuntimeError(
            f"No generated versions in {settings.suites_dir}. "
            "Run the full pipeline first."
        )
    version = state.get("version")
    if not version:
        version = interrupt({"question": "Which suite version should run?", "options": versions})
    if version not in versions:
        raise ValueError(f"Version {version} does not exist. Available: {versions}")
    return {
        "version": version,
        "suite_dir": str(settings.suites_dir / version / "generated"),
    }


def _after_report(s: PipelineState) -> str:
    return "deploy_github" if s.get("deploy") and s.get("report_path") else END


def _after_run(s: PipelineState) -> str:
    metrics = s.get("metrics")
    if is_100_percent(metrics):
        return "build_report"
    if not metrics:
        return "stop_on_failure"
    return "review_scripts"


def build(checkpointer: BaseCheckpointSaver | None = None):
    g = StateGraph(PipelineState)
    g.add_node("select_version", select_version)
    g.add_node("run_tests", run_tests)
    g.add_node("review_scripts", review_scripts)
    g.add_node("stop_on_failure", stop_on_failure)
    g.add_node("build_report", build_report)
    g.add_node("deploy_github", deploy_github)

    g.add_edge(START, "select_version")
    g.add_edge("select_version", "run_tests")
    g.add_conditional_edges(
        "run_tests",
        _after_run,
        ["build_report", "review_scripts", "stop_on_failure"],
    )
    g.add_edge("review_scripts", "run_tests")
    g.add_edge("stop_on_failure", END)
    g.add_conditional_edges("build_report", _after_report, ["deploy_github", END])
    g.add_edge("deploy_github", END)
    return g.compile(checkpointer=checkpointer)


graph = build()
