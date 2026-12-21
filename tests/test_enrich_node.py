import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from qa_orchestrator.graphs.full_pipeline import _after_analyze
from qa_orchestrator.nodes.enrich import enrich_requirements


class EnrichRequirementsTests(unittest.TestCase):
    def test_analysis_routes_to_enrichment_when_requirements_exist(self):
        self.assertEqual(
            _after_analyze({"requirements": [{"key": "AIT-123"}]}),
            "map_selectors",
        )
        self.assertEqual(_after_analyze({"requirements": []}), "__end__")

    def test_enriches_ui_requirement_with_jira_and_playwright_context(self):
        async def run():
            jira = {"fields": {"description": "Complete Jira details"}}
            with (
                patch(
                    "qa_orchestrator.nodes.enrich.has_jira_tool",
                    new=AsyncMock(return_value=True),
                ),
                patch(
                    "qa_orchestrator.nodes.enrich.call_jira",
                    new=AsyncMock(return_value=jira),
                ) as call_jira,
                patch(
                    "qa_orchestrator.nodes.enrich.has_tool",
                    new=AsyncMock(return_value=True),
                ),
                patch(
                    "qa_orchestrator.nodes.enrich.call",
                    new=AsyncMock(side_effect=[
                        None,
                        "accessible snapshot",
                        [{"tag": "input", "id": "email"}],
                    ]),
                ) as call,
            ):
                output = await enrich_requirements({
                    "requirements": [{
                        "key": "AIT-123",
                        "test_type": "ui",
                    }],
                })
                call_jira.assert_awaited_once_with(
                    "jira_get_issue",
                    issue_key="AIT-123",
                    fields="summary,description,issuetype,priority,labels,status,comment",
                )
                self.assertEqual(call.await_args_list[0].args[0], "browser_navigate")
                self.assertEqual(call.await_args_list[1].args[0], "browser_snapshot")
                self.assertEqual(call.await_args_list[2].args[0], "browser_evaluate")
                self.assertIn(
                    "document.querySelectorAll",
                    call.await_args_list[2].kwargs["function"],
                )
                return output

        output = asyncio.run(run())
        requirement = output["requirements"][0]
        self.assertEqual(
            requirement["jira_context"],
            {"fields": {"description": "Complete Jira details"}},
        )
        self.assertEqual(
            requirement["ui_context"]["snapshot"],
            "accessible snapshot",
        )
        self.assertEqual(
            requirement["ui_context"]["selectors"],
            [{"tag": "input", "id": "email"}],
        )

    def test_api_requirement_does_not_navigate(self):
        async def run():
            with (
                patch(
                    "qa_orchestrator.nodes.enrich.has_jira_tool",
                    new=AsyncMock(return_value=False),
                ),
                patch(
                    "qa_orchestrator.nodes.enrich.has_tool",
                    new=AsyncMock(),
                ) as has_tool,
            ):
                output = await enrich_requirements({
                    "requirements": [{
                        "key": "AIT-123",
                        "test_type": "api",
                    }],
                })
                has_tool.assert_not_awaited()
                return output

        output = asyncio.run(run())
        self.assertNotIn("ui_context", output["requirements"][0])


if __name__ == "__main__":
    unittest.main()
