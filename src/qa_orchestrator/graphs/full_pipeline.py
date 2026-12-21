"""Full flow: Jira -> mapping -> Playwright -> validation -> report."""
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from qa_orchestrator.nodes.analyze import analyze_requirements
from qa_orchestrator.nodes.enrich import enrich_requirements
from qa_orchestrator.nodes.execute import check_pass_rate, execute_tests, is_100_percent
from qa_orchestrator.nodes.generate import create_playwright_scripts
from qa_orchestrator.nodes.report import build_metrics_report, success_message
from qa_orchestrator.nodes.review import review_scripts
from qa_orchestrator.state import PipelineState


def _after_analyze(state: PipelineState) -> str:
    return "map_selectors" if state.get("requirements") else END


def _after_check(state: PipelineState) -> str:
    return "build_metrics_report" if state.get("pass_100") else "review_scripts"


def build(checkpointer: BaseCheckpointSaver | None = None):
    graph = StateGraph(PipelineState)
    graph.add_node("analyze_jira", analyze_requirements)
    graph.add_node("map_selectors", enrich_requirements)
    graph.add_node("create_playwright_scripts", create_playwright_scripts)
    graph.add_node("execute_tests", execute_tests)
    graph.add_node("check_pass_rate", check_pass_rate)
    graph.add_node("review_scripts", review_scripts)
    graph.add_node("build_metrics_report", build_metrics_report)
    graph.add_node("success_message", success_message)

    graph.add_edge(START, "analyze_jira")
    graph.add_conditional_edges(
        "analyze_jira",
        _after_analyze,
        ["map_selectors", END],
    )
    graph.add_edge("map_selectors", "create_playwright_scripts")
    graph.add_edge("create_playwright_scripts", "execute_tests")
    graph.add_edge("execute_tests", "check_pass_rate")
    graph.add_conditional_edges(
        "check_pass_rate",
        _after_check,
        ["build_metrics_report", "review_scripts"],
    )
    graph.add_edge("review_scripts", "execute_tests")
    graph.add_edge("build_metrics_report", "success_message")
    graph.add_edge("success_message", END)
    return graph.compile(checkpointer=checkpointer)


# Backward compatibility for tests and integrations.
def _after_run(state: PipelineState) -> str:
    return "build_report" if is_100_percent(state.get("metrics")) else "review_scripts"


graph = build()
