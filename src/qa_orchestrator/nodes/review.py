"""Review failures and fix only existing Playwright scripts."""
import asyncio
import ast
import re
from pathlib import Path

from pydantic import BaseModel, Field

from ..config import settings
from ..llm import ainvoke_with_retry, get_llm
from ..mcp_client import call, has_tool
from ..state import PipelineState


class ScriptCorrection(BaseModel):
    path: str = Field(description="Playwright file name inside the suite")
    code: str = Field(description="Complete valid TypeScript file content")


class ReviewResult(BaseModel):
    corrections: list[ScriptCorrection] = Field(default_factory=list)
    explanation: str


SYSTEM = """You are a senior QA engineer specialized in Playwright.
Fix only existing Playwright test blocks that failed.
Compare cases with Jira, address the root cause, and preserve scenarios.
Keep every test block with STATUS PASS byte-for-byte equivalent after whitespace
normalization. Do not change passing assertions, selectors, setup, or descriptions.
Do not use test.skip, test.fixme, TODO, weakened assertions, or new files.
Use real @playwright/test APIs and already mapped stable selectors.
Return only valid corrections and briefly explain the changes."""


def _clean(text: str) -> str:
    return re.sub(r"^```(?:typescript|ts)?\s*|\s*```$", "", text.strip(), flags=re.M).strip() + "\n"


def _decode_title(raw: str, quote: str) -> str:
    if quote == "`":
        return raw.replace("\\`", "`").replace("\\$", "$")
    try:
        return ast.literal_eval(f"{quote}{raw}{quote}")
    except (SyntaxError, ValueError):
        return raw


def _matching_brace(code: str, opening: int) -> int | None:
    depth = 0
    quote = ""
    escaped = False
    in_line_comment = False
    in_block_comment = False
    index = opening
    while index < len(code):
        char = code[index]
        next_char = code[index + 1] if index + 1 < len(code) else ""
        if in_line_comment:
            if char == "\n":
                in_line_comment = False
            index += 1
            continue
        if in_block_comment:
            if char == "*" and next_char == "/":
                in_block_comment = False
                index += 2
            else:
                index += 1
            continue
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = ""
            index += 1
            continue
        if char == "/" and next_char == "/":
            in_line_comment = True
            index += 2
            continue
        if char == "/" and next_char == "*":
            in_block_comment = True
            index += 2
            continue
        if char in "'\"`":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def _test_block(code: str, description: str) -> str | None:
    for match in re.finditer(r"\btest\s*\(", code):
        index = match.end()
        while index < len(code) and code[index].isspace():
            index += 1
        if index >= len(code) or code[index] not in "'\"`":
            continue
        quote = code[index]
        index += 1
        title_start = index
        escaped = False
        while index < len(code):
            char = code[index]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                break
            index += 1
        if index >= len(code):
            continue
        title = _decode_title(code[title_start:index], quote)
        if title != description:
            continue
        comma = code.find(",", index + 1)
        if comma < 0:
            continue
        opening = code.find("{", comma + 1)
        if opening < 0:
            continue
        closing = _matching_brace(code, opening)
        if closing is None:
            continue
        end = code.find(";", closing + 1)
        if end < 0:
            continue
        return code[match.start():end + 1]
    return None


def _normalized(block: str) -> str:
    return re.sub(r"\s+", "", block)


def _script_key(path: Path) -> str:
    return path.stem.removesuffix(".spec")


def _preservation_error(
    original: str,
    corrected: str,
    passing: list[dict],
) -> str | None:
    for test in passing:
        description = test.get("description")
        if not description:
            continue
        original_block = _test_block(original, description)
        if original_block is None:
            continue
        corrected_block = _test_block(corrected, description)
        if corrected_block is None or _normalized(original_block) != _normalized(corrected_block):
            return f"Correction changed passing test: {description}"
    if original == corrected:
        return "Correction did not change the Playwright file"
    return None


async def _playwright_context(has_ui_failure: bool) -> dict:
    if not has_ui_failure:
        return {}
    navigate = settings.tool_playwright_navigate
    snapshot = settings.tool_playwright_snapshot
    if not await has_tool(navigate) or not await has_tool(snapshot):
        return {}
    await call(navigate, url=settings.base_url)
    return {
        "url": settings.base_url,
        "snapshot": await call(snapshot),
    }


async def review_scripts(state: PipelineState) -> PipelineState:
    suite_dir = Path(state["suite_dir"])
    metrics = state.get("metrics", {})
    failure_report = state.get("failure_report", {})
    failing = failure_report.get(
        "failures",
        [test for test in metrics.get("tests", []) if test.get("status") != "PASS"],
    )
    files = [
        Path(path)
        for path in state.get("playwright_files", [])
        if Path(path).suffix == ".ts"
    ]
    if not files:
        files = sorted(suite_dir.glob("*.spec.ts"))

    suite_resolved = await asyncio.to_thread(suite_dir.resolve)
    current_files = []
    for path in files:
        resolved = await asyncio.to_thread(path.resolve)
        if resolved == suite_resolved or suite_resolved in resolved.parents:
            current_files.append(path)
    files = current_files

    failing_keys = {test.get("key") for test in failing if test.get("key")}
    if failing_keys:
        files = [
            path for path in files
            if _script_key(path) in failing_keys
        ]

    source = {}
    for path in files:
        source[str(path)] = await asyncio.to_thread(path.read_text)

    has_ui_failure = any(
        re.search(r"\bpage\b", source[str(path)])
        for path in files
        if str(path) in source
    )
    playwright_context = await _playwright_context(has_ui_failure)
    focused_failures = [
        {
            "key": test.get("key"),
            "description": test.get("description"),
            "message": test.get("message"),
        }
        for test in failing
    ]
    prompt = (
        f"Current pass rate: {failure_report.get('pass_rate', metrics.get('pass_rate', 0))}%\n"
        f"Failing tests:\n{focused_failures}\n"
        f"Passing tests that must remain unchanged:\n"
        f"{[test.get('description') for test in failure_report.get('tests', metrics.get('tests', [])) if test.get('status') == 'PASS']}\n"
        f"Playwright MCP UI context:\n{playwright_context or '(unavailable)'}\n"
        f"Playwright files:\n{source}\n"
        "Fix the necessary files and explain the changes."
    )
    llm = (
        await asyncio.to_thread(get_llm, max_output_tokens=12000)
    ).with_structured_output(ReviewResult)
    result: ReviewResult = await ainvoke_with_retry(
        llm,
        [("system", SYSTEM), ("human", prompt)],
    )

    allowed = {
        await asyncio.to_thread(path.resolve): path
        for path in files
    }
    errors = list(state.get("errors", []))
    corrections = []
    for correction in result.corrections:
        candidate = Path(correction.path)
        if not candidate.is_absolute():
            candidate = suite_dir / candidate
        resolved = await asyncio.to_thread(candidate.resolve)
        if resolved not in allowed:
            errors.append(f"Review rejected invalid path: {correction.path}")
            continue
        code = _clean(correction.code)
        path = allowed[resolved]
        original = await asyncio.to_thread(path.read_text)
        key = _script_key(path)
        passing = [
            test
            for test in failure_report.get("tests", metrics.get("tests", []))
            if test.get("status") == "PASS"
            and (test.get("key") == key or not test.get("key"))
        ]
        preservation_error = _preservation_error(original, code, passing)
        if preservation_error:
            errors.append(f"Review rejected correction for {path}: {preservation_error}")
            continue
        corrections.append((path, code))

    corrected = []
    for path, code in corrections:
        await asyncio.to_thread(path.write_text, code, encoding="utf-8")
        corrected.append(str(path))

    if not corrected:
        errors.append("Review did not produce valid corrections for failing tests.")

    attempts = state.get("review", {}).get("attempts", 0) + 1
    return {
        "errors": errors,
        "review": {
            "attempted": True,
            "attempts": attempts,
            "explanation": result.explanation,
            "corrected_files": corrected,
            "pass_rate": metrics.get("pass_rate", 0),
        },
    }


async def stop_on_failure(state: PipelineState) -> PipelineState:
    errors = list(state.get("errors", []))
    errors.append("Execution did not produce usable metrics.")
    return {"errors": errors}
