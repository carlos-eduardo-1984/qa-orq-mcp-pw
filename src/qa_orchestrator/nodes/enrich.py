"""Enrich requirements with Jira details and real UI evidence."""

from ..config import settings
from ..mcp_client import call, call_jira, has_jira_tool, has_tool
from ..state import PipelineState

_SELECTOR_SCRIPT = """() => Array.from(document.querySelectorAll(
  '[id],[name],[data-testid],[aria-label],button,a,input,textarea,select,[role]'
)).slice(0, 120).map(el => ({
  tag: el.tagName.toLowerCase(),
  id: el.id || null,
  name: el.getAttribute('name'),
  data_testid: el.getAttribute('data-testid'),
  aria_label: el.getAttribute('aria-label'),
  placeholder: el.getAttribute('placeholder'),
  role: el.getAttribute('role'),
  text: (el.innerText || el.textContent || '').trim().slice(0, 100)
}))"""


async def _jira_context(key: str):
    if not await has_jira_tool(settings.tool_jira_get):
        return {}
    return await call_jira(
        settings.tool_jira_get,
        issue_key=key,
        fields="summary,description,issuetype,priority,labels,status,comment",
    )


async def _ui_context(test_type: str) -> dict:
    if test_type == "api":
        return {}
    navigate = settings.tool_playwright_navigate
    snapshot = settings.tool_playwright_snapshot
    evaluate = settings.tool_playwright_evaluate
    if not await has_tool(navigate) or not await has_tool(snapshot):
        return {}

    await call(navigate, url=settings.base_url)
    ui_snapshot = await call(snapshot)
    ui_context = {
        "url": settings.base_url,
        "snapshot": ui_snapshot,
    }
    if await has_tool(evaluate):
        ui_context["selectors"] = await call(evaluate, function=_SELECTOR_SCRIPT)
    return ui_context


async def enrich_requirements(state: PipelineState) -> PipelineState:
    errors = list(state.get("errors", []))
    enriched = []

    for requirement in state.get("requirements", []):
        item = dict(requirement)
        key = item["key"]
        jira_context = await _jira_context(key)
        ui_context = await _ui_context(item["test_type"])
        if jira_context:
            item["jira_context"] = jira_context
        if ui_context:
            item["ui_context"] = ui_context
        enriched.append(item)

    return {
        "requirements": enriched,
        "errors": errors,
    }
