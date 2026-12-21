"""Direct Jira Cloud access through the Atlassian gateway using JIRA_CLOUD_ID + JIRA_API_TOKEN."""
from typing import Any

import httpx

from .config import settings

FIELDS = ["summary", "description", "issuetype", "priority", "labels", "status"]


def adf_to_text(node: Any) -> str:
    """Convert Atlassian Document Format (v3 description) to plain text."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(adf_to_text(n) for n in node)
    t = node.get("type")
    if t == "text":
        return node.get("text", "")
    inner = adf_to_text(node.get("content"))
    if t in ("paragraph", "heading", "codeBlock", "blockquote", "tableRow"):
        return inner + "\n"
    if t == "listItem":
        return "- " + inner.strip() + "\n"
    if t in ("tableCell", "tableHeader"):
        return inner.strip() + " | "
    if t == "hardBreak":
        return "\n"
    return inner


def _check() -> None:
    missing = [n for n, v in (("JIRA_CLOUD_ID", settings.jira_cloud_id),
                              ("JIRA_API_TOKEN", settings.jira_api_token),
                              ("JIRA_USERNAME", settings.jira_username)) if not v]
    if missing:
        raise RuntimeError(f"Missing variables: {', '.join(missing)}")


def _norm(issue: dict) -> dict:
    f = issue.get("fields", {})
    return {
        "key": issue["key"],
        "summary": f.get("summary", ""),
        "description": adf_to_text(f.get("description")).strip(),
        "type": (f.get("issuetype") or {}).get("name"),
        "priority": (f.get("priority") or {}).get("name"),
        "labels": f.get("labels", []),
    }


async def search(jql: str, limit: int = 50) -> list[dict]:
    _check()
    base = f"https://api.atlassian.com/ex/jira/{settings.jira_cloud_id}/rest/api/3"
    issues: list[dict] = []
    token: str | None = None
    async with httpx.AsyncClient(auth=(settings.jira_username, settings.jira_api_token),
                                 headers={"Accept": "application/json"}, timeout=30) as c:
        while len(issues) < limit:
            body: dict[str, Any] = {"jql": jql, "fields": FIELDS,
                                    "maxResults": min(50, limit - len(issues))}
            if token:
                body["nextPageToken"] = token
            r = await c.post(f"{base}/search/jql", json=body)
            if r.status_code in (401, 403):
                raise RuntimeError(f"Jira denied access ({r.status_code}). Check JIRA_USERNAME, "
                                   f"JIRA_API_TOKEN, JIRA_CLOUD_ID, and token scopes "
                                   f"(read:jira-work). Response: {r.text[:200]}")
            r.raise_for_status()
            data = r.json()
            issues += data.get("issues", [])
            token = data.get("nextPageToken")
            if not token:
                break
    return [_norm(i) for i in issues]
