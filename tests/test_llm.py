import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from langchain_google_genai.chat_models import GoogleAPIError

from qa_orchestrator.llm import ainvoke_with_retry


class RetryTests(unittest.TestCase):
    def test_retries_503_until_success(self):
        llm = AsyncMock()
        llm.ainvoke.side_effect = [
            GoogleAPIError(503, {"error": {"code": 503, "status": "UNAVAILABLE"}}),
            GoogleAPIError(503, {"error": {"code": 503, "status": "UNAVAILABLE"}}),
            "ok",
        ]

        with patch("qa_orchestrator.llm.asyncio.sleep", new=AsyncMock()) as sleep:
            result = asyncio.run(ainvoke_with_retry(llm, [("human", "test")]))

        self.assertEqual(result, "ok")
        self.assertEqual(llm.ainvoke.await_count, 3)
        self.assertEqual(
            [call.args[0] for call in sleep.await_args_list],
            [1, 2],
        )

    def test_does_not_retry_non_transient_google_error(self):
        llm = AsyncMock()
        llm.ainvoke.side_effect = GoogleAPIError(
            400,
            {"error": {"code": 400, "status": "INVALID_ARGUMENT"}},
        )

        with patch("qa_orchestrator.llm.asyncio.sleep", new=AsyncMock()) as sleep:
            with self.assertRaises(GoogleAPIError):
                asyncio.run(ainvoke_with_retry(llm, [("human", "test")]))

        self.assertEqual(llm.ainvoke.await_count, 1)
        sleep.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
