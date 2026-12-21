"""Single client for Jira, Playwright, and GitHub MCP servers."""
import asyncio
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp.client import stdio as mcp_stdio

from .config import settings

_tools: dict[str, Any] | None = None
_jira_tools: dict[str, Any] | None = None


def _load_tools_sync(server_names: list[str] | None = None) -> list[Any]:
    config_text = settings.mcp_config.read_text()
    cfg = _expand(json.loads(config_text))
    if server_names is not None:
        cfg = {name: cfg[name] for name in server_names if name in cfg}
    elif settings.jira_backend != "mcp":
        cfg.pop("jira", None)
    for server in cfg.values():
        command = server.get("command")
        if command and not Path(command).is_absolute():
            resolved = shutil.which(command)
            if not resolved:
                raise RuntimeError(f"MCP command not found: {command}")
            server["command"] = resolved

    original_get_executable_command = mcp_stdio._get_executable_command
    mcp_stdio._get_executable_command = lambda command: command
    original_tempdir = tempfile.tempdir
    tempfile.tempdir = os.environ.get("TEMP") or os.environ.get("TMP") or str(settings.root)
    client = MultiServerMCPClient(cfg)
    try:
        return asyncio.run(client.get_tools())
    finally:
        mcp_stdio._get_executable_command = original_get_executable_command
        tempfile.tempdir = original_tempdir


def _invoke_tool_sync(tool: Any, args: dict[str, Any]) -> Any:
    return asyncio.run(tool.ainvoke(args))


def _expand(v: Any) -> Any:
    if isinstance(v, str):
        return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), v)
    if isinstance(v, dict):
        return {k: _expand(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_expand(x) for x in v]
    return v


async def get_tools() -> dict[str, Any]:
    global _tools
    if _tools is None:
        tools = await asyncio.to_thread(_load_tools_sync)
        _tools = {t.name: t for t in tools}
    return _tools


async def get_jira_tools() -> dict[str, Any]:
    global _jira_tools
    if _jira_tools is None:
        tools = await asyncio.to_thread(_load_tools_sync, ["jira"])
        _jira_tools = {t.name: t for t in tools}
    return _jira_tools


def _parse(raw: Any) -> Any:
    if isinstance(raw, list):  # content blocks
        raw = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    return raw


async def has_tool(name: str) -> bool:
    return name in await get_tools()


async def has_jira_tool(name: str) -> bool:
    return name in await get_jira_tools()


async def call(name: str, **args: Any) -> Any:
    tools = await get_tools()
    if name not in tools:
        raise KeyError(f"MCP tool '{name}' not found. Available: {sorted(tools)}")
    result = await asyncio.to_thread(_invoke_tool_sync, tools[name], args)
    return _parse(result)


async def call_jira(name: str, **args: Any) -> Any:
    tools = await get_jira_tools()
    if name not in tools:
        raise KeyError(f"Jira MCP tool '{name}' not found. Available: {sorted(tools)}")
    result = await asyncio.to_thread(_invoke_tool_sync, tools[name], args)
    return _parse(result)
