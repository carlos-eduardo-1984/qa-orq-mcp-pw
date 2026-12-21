"""Central configuration. MCP tool names live here; adjust them for the
server in use (run `qa-orch tools` to list available tools)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parents[2]
load_dotenv(dotenv_path=ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    # Jira
    jira_project: str = os.getenv("JIRA_PROJECT", "AIT")
    jira_label: str = os.getenv("JIRA_LABEL", "test")
    jira_cloud_id: str = os.getenv("JIRA_CLOUD_ID", "")
    jira_api_token: str = os.getenv("JIRA_API_TOKEN", "")
    jira_username: str = os.getenv("JIRA_USERNAME", "")
    jira_backend: str = os.getenv("JIRA_BACKEND", "rest").lower()  # rest | mcp

    # LLM
    model: str = os.getenv("QA_MODEL", "gemini-2.5-pro")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")

    # System under test
    base_url: str = os.getenv("BASE_URL", "https://qaplayground.com/practice/input-fields")
    api_url: str = os.getenv("API_URL", "https://jsonplaceholder.typicode.com/comments")
    headless: str = os.getenv("HEADLESS", "True")
    playwright_workers: str = os.getenv("PLAYWRIGHT_WORKERS", "50%")

    # GitHub
    github_owner: str = os.getenv("GITHUB_OWNER", "")
    github_repo: str = os.getenv("GITHUB_REPO", "")
    github_base_branch: str = os.getenv("GITHUB_BASE_BRANCH", "main")

    # Paths
    root: Path = ROOT
    suites_dir: Path = ROOT / "suites"
    results_dir: Path = ROOT / "results"
    reports_dir: Path = ROOT / "reports"
    mcp_config: Path = ROOT / "mcp_servers.json"

    # MCP tool names (overridable by environment variables)
    tool_jira_search: str = os.getenv("TOOL_JIRA_SEARCH", "jira_search")
    tool_jira_get: str = os.getenv("TOOL_JIRA_GET", "jira_get_issue")
    tool_playwright_navigate: str = os.getenv(
        "TOOL_PLAYWRIGHT_NAVIGATE", "browser_navigate"
    )
    tool_playwright_snapshot: str = os.getenv(
        "TOOL_PLAYWRIGHT_SNAPSHOT", "browser_snapshot"
    )
    tool_playwright_evaluate: str = os.getenv(
        "TOOL_PLAYWRIGHT_EVALUATE", "browser_evaluate"
    )
    tool_gh_branch: str = os.getenv("TOOL_GH_BRANCH", "create_branch")
    tool_gh_push: str = os.getenv("TOOL_GH_PUSH", "push_files")
    tool_gh_pr: str = os.getenv("TOOL_GH_PR", "create_pull_request")


settings = Settings()
