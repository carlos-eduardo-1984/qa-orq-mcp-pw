from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    """Analyzed requirement (structured LLM output)."""
    key: str = Field(description="Jira key, e.g. AIT-123")
    summary: str
    test_type: Literal["ui", "api", "both"]
    preconditions: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str]
    scenarios: list[str] = Field(description="Positive, negative, and edge test scenarios")


class PipelineState(TypedDict, total=False):
    # input
    jql: str
    bump: Literal["minor", "patch"]
    deploy: bool
    # analysis
    requirements: list[dict[str, Any]]
    # script creation
    version: str
    suite_dir: str
    playwright_files: list[str]
    # execution
    run: dict[str, Any]
    review: dict[str, Any]
    failure_report: dict[str, Any]
    # report
    metrics: dict[str, Any]
    report_path: str
    generated_dir: str
    pass_100: bool
    pass_rate: float
    success_message: str
    # deploy
    deploy_info: dict[str, Any]
    errors: list[str]
