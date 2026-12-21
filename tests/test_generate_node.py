import unittest

from qa_orchestrator.nodes.generate import _validate


class GenerateValidationTests(unittest.TestCase):
    def test_accepts_playwright_test_with_story_key(self):
        code = """import { test, expect } from '@playwright/test';

test.describe('AIT-123', () => {
  test('validates the scenario', async ({ page }) => {
    await page.goto(process.env.BASE_URL ?? 'https://example.test');
    await expect(page.getByRole('button')).toBeVisible();
  });
});"""
        _validate(code, "AIT-123")

    def test_rejects_forbidden_skip(self):
        code = """import { test } from '@playwright/test';
test.skip('AIT-123', async () => {});"""
        with self.assertRaisesRegex(ValueError, "forbidden"):
            _validate(code, "AIT-123")

    def test_rejects_missing_story_key(self):
        code = """import { test } from '@playwright/test';
test('scenario', async () => {});"""
        with self.assertRaisesRegex(ValueError, "missing"):
            _validate(code, "AIT-123")


if __name__ == "__main__":
    unittest.main()
