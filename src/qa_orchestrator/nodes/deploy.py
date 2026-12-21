"""Node 5: publish suite + report to GitHub via GitHub MCP (branch + PR)."""
import asyncio
from pathlib import Path

from ..config import settings
from ..mcp_client import call
from ..state import PipelineState


def _collect(version: str) -> list[dict]:
    files = []
    for base, rel in ((settings.suites_dir / version, f"suites/{version}"),
                      (settings.reports_dir / version, f"reports/{version}")):
        for p in sorted(Path(base).rglob("*")):
            if p.is_file():
                files.append({"path": f"{rel}/{p.relative_to(base).as_posix()}",
                              "content": p.read_text(encoding="utf-8")})
    return files


async def deploy_github(state: PipelineState) -> PipelineState:
    version = state["version"]
    owner, repo = settings.github_owner, settings.github_repo
    branch = f"qa/{version}"
    info: dict = {"branch": branch}

    try:
        await call(settings.tool_gh_branch, owner=owner, repo=repo, branch=branch,
                   from_branch=settings.github_base_branch)
    except Exception as e:
        info["branch_note"] = str(e)[:200]

    m = state.get("metrics", {})
    files = await asyncio.to_thread(_collect, version)
    await call(settings.tool_gh_push, owner=owner, repo=repo, branch=branch, files=files,
               message=f"qa: suite {version} + report ({m.get('pass_rate', '?')}% pass)")
    info["files"] = [f["path"] for f in files]

    pr = await call(settings.tool_gh_pr, owner=owner, repo=repo, title=f"QA {version}",
                    head=branch, base=settings.github_base_branch,
                    body=(f"Playwright suite **{version}**\n\n"
                          f"- Tests: {m.get('total', '?')}\n- Pass: {m.get('pass_rate', '?')}%\n"
                          f"- Failures: {m.get('status', {}).get('FAIL', '?')}\n"))
    info["pull_request"] = pr
    return {"deploy_info": info}
