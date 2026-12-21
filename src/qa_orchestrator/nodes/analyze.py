"""Node 1: query Jira (project AIT, label test) and analyze requirements."""
import asyncio
import json

from ..config import settings
from .. import jira_client
from ..llm import ainvoke_with_retry, get_llm
from ..mcp_client import call
from ..state import PipelineState, Requirement

SYSTEM = """You are a senior QA analyst. Given a Jira item, extract:
- test type (ui = browser, api = REST, both)
- preconditions
- objective and verifiable acceptance criteria
- test scenarios (positive, negative, and edge cases)
Do not invent functionality absent from the item. Respond in English."""


def _norm(issue: dict) -> dict:
    f = issue.get("fields", issue)
    return {
        "key": issue.get("key"),
        "summary": f.get("summary", ""),
        "description": f.get("description") or "",
        "type": (f.get("issuetype") or {}).get("name") if isinstance(f.get("issuetype"), dict) else f.get("issuetype"),
        "priority": (f.get("priority") or {}).get("name") if isinstance(f.get("priority"), dict) else f.get("priority"),
    }


async def analyze_requirements(state: PipelineState) -> PipelineState:
    jql = state.get("jql") or (
        f'project = {settings.jira_project} AND labels = "{settings.jira_label}" ORDER BY key ASC'
    )
    if settings.jira_backend == "mcp":
        res = await call(settings.tool_jira_search, jql=jql,
                         fields="summary,description,issuetype,priority,labels,status", limit=50)
        issues = [_norm(i) for i in (res.get("issues", []) if isinstance(res, dict) else res)]
    else:
        issues = await jira_client.search(jql)
    if not issues:
        return {"jql": jql, "requirements": [], "errors": [f"No items found for: {jql}"]}

    llm = (await asyncio.to_thread(get_llm)).with_structured_output(Requirement)

    async def one(issue: dict) -> dict:
        n = issue
        req: Requirement = await ainvoke_with_retry(
            llm,
            [("system", SYSTEM), ("human", json.dumps(n, ensure_ascii=False, indent=2))],
        )
        req.key = n["key"]
        return req.model_dump()

    reqs = await asyncio.gather(*(one(i) for i in issues))
    return {"jql": jql, "requirements": list(reqs)}
