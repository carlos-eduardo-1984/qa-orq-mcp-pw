"""Node 3: create versioned Playwright scripts from Jira requirements."""
import asyncio
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from ..config import settings
from ..llm import ainvoke_with_retry, get_llm, text_of
from ..mcp_client import call, has_tool
from ..playwright_cli import command as playwright_command
from ..state import PipelineState
from ..versioning import next_version

SYSTEM = """Generate one valid TypeScript file for @playwright/test without markdown.
Rules:
- Import test and expect from "@playwright/test".
- Use test.describe("<key>", ...) and test("<description>", async ({ page }) => {...}) for each scenario.
- For UI, use page.goto(process.env.BASE_URL ?? "<url>"), stable locators, and expect.
- For API, use the request fixture and request.get/post with process.env.API_URL.
- Use only real Playwright APIs. Do not use test.skip, test.fixme, TODO, or placeholders.
- Treat the selectors mapped by Playwright MCP as the source of truth.
- Do not invent functionality, endpoints, request bodies, or expected behavior.
- Each test must validate one requirement scenario and include the Jira key in the describe.
- Respond only with the complete TypeScript code."""

_FORBIDDEN = re.compile(
    r"(?im)\b(?:test\.(?:skip|fixme)|TODO|FIXME)\b|"
    r"\b(?:page\.setContent|page\.evaluate)\s*\("
)


def _clean(text: str) -> str:
    return re.sub(r"^```(?:typescript|ts)?\s*|\s*```$", "", text.strip(), flags=re.M).strip() + "\n"


def _validate(code: str, key: str) -> None:
    if '@playwright/test' not in code:
        raise ValueError("File must import @playwright/test")
    if _FORBIDDEN.search(code):
        raise ValueError("Code contains a forbidden feature")
    if not re.search(r"\btest\s*\(", code):
        raise ValueError("File must contain test(...) cases")
    if key not in code:
        raise ValueError(f"File is missing requirement key {key}")


def _list_test(code: str, key: str) -> tuple[bool, str]:
    try:
        _validate(code, key)
    except ValueError as exc:
        return False, str(exc)

    with tempfile.TemporaryDirectory(dir=settings.root) as directory:
        path = Path(directory) / f"{key}.spec.ts"
        path.write_text(code, encoding="utf-8")
        relative_path = path.relative_to(settings.root).as_posix()
        proc = subprocess.run(
            playwright_command("test", "--list", relative_path),
            cwd=settings.root,
            capture_output=True,
            text=True,
            check=False,
        )
    return proc.returncode == 0, (proc.stdout + proc.stderr)[-2500:]


async def _playwright_hint(req: dict) -> str:
    """Fallback snapshot when the selector-mapping node was not used."""
    if req["test_type"] == "api":
        return ""
    navigate = settings.tool_playwright_navigate
    snapshot = settings.tool_playwright_snapshot
    if not await has_tool(navigate) or not await has_tool(snapshot):
        return ""
    await call(navigate, url=settings.base_url)
    ui = await call(snapshot)
    return json.dumps({"url": settings.base_url, "snapshot": ui}, ensure_ascii=False)[:8000]


async def create_playwright_scripts(state: PipelineState) -> PipelineState:
    reqs = state.get("requirements", [])
    version = state.get("version") or await asyncio.to_thread(
        next_version, state.get("bump", "patch")
    )
    suite_dir = settings.suites_dir / version
    await asyncio.to_thread(suite_dir.mkdir, parents=True, exist_ok=True)
    llm = await asyncio.to_thread(get_llm, max_output_tokens=8000)
    errors: list[str] = []

    async def one(req: dict) -> str | None:
        ui_context = req.get("ui_context")
        if ui_context:
            playwright_hint = json.dumps(ui_context, ensure_ascii=False)
        else:
            playwright_hint = await _playwright_hint(req)
        prompt = (
            f"Suite version: {version}\n"
            f"Requirement:\n{json.dumps(req, ensure_ascii=False, indent=2)}\n"
            f"UI state and selectors:\n{playwright_hint or '(unavailable)'}"
        )
        msgs = [("system", SYSTEM), ("human", prompt)]
        code = _clean(text_of(await ainvoke_with_retry(llm, msgs)))

        for attempt in range(3):
            ok, output = await asyncio.to_thread(_list_test, code, req["key"])
            if ok:
                break
            if attempt < 2:
                msgs += [
                    ("assistant", code),
                    ("human", f"Validation failed:\n{output}\nFix the complete file."),
                ]
                code = _clean(text_of(await ainvoke_with_retry(llm, msgs)))
            else:
                errors.append(f"{req['key']}: Playwright validation failed: {output}")
                return None

        path = suite_dir / f"{req['key']}.spec.ts"
        await asyncio.to_thread(path.write_text, code, encoding="utf-8")
        return str(path)

    files = [f for f in await asyncio.gather(*(one(r) for r in reqs)) if f]
    manifest = json.dumps(
        {
            "version": version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "jql": state.get("jql"),
            "requirements": [
                {"key": r["key"], "summary": r["summary"], "type": r["test_type"]}
                for r in reqs
            ],
        },
        ensure_ascii=False,
        indent=2,
    )
    await asyncio.to_thread((suite_dir / "manifest.json").write_text, manifest)
    output: PipelineState = {
        "version": version,
        "suite_dir": str(suite_dir),
        "playwright_files": files,
    }
    if errors:
        output["errors"] = state.get("errors", []) + errors
    return output


# Backward compatibility.
create_scripts = create_playwright_scripts
