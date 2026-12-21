# Task: generate UI tests for QA Playground - Input Fields

## Goal

Use Playwright MCP to explore the live page and generate `input_fields.spec.ts`
for `@playwright/test`. The target is `BASE_URL`:
https://qaplayground.com/practice/input-fields

## Required workflow

1. Navigate to `BASE_URL` and collect the accessible snapshot.
2. Use `browser_evaluate` to verify selectors, element states, values, and text.
3. Exercise each flow and record actual behavior.
4. Reload between flows to prevent state leakage.
5. Generate only verified Playwright locators and assertions.

## Rules

- Use `test.describe` and `test` from `@playwright/test`.
- Use stable locators such as `getByRole`, `getByLabel`, `getByPlaceholder`, or
  a verified `data-testid`/`id`.
- Never use snapshot refs such as `ref=e12`.
- Never weaken assertions or change expected behavior to make tests pass.
- Do not use `test.skip`, `test.fixme`, `page.evaluate`, or placeholders.
- Keep one test per scenario.
- Use `process.env.BASE_URL` for navigation.

## Delivery

Return the complete TypeScript file and a short report of verified selectors,
observed behavior, and any defects or specification mismatches.
