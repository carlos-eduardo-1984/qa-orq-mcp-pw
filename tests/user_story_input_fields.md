# User Story: Reliable text fields on the Input Fields page

## Story
**As a** user filling in information on the Input Fields page,
**I want** text fields to keep exactly what I type and to respect the fields I am not allowed to change,
**so that** I can trust that my information is captured correctly.

## Business value
Wrong, cut-off or unexpectedly editable data leads to rework and loss of trust. Automated checks show quickly whether these basic behaviours still work after a change.

## Scope
**In:** the six text field situations on https://qaplayground.com/practice/input-fields
**Out:** other pages, login and sign-up, APIs, performance and accessibility.

## Acceptance criteria
Each criterion starts on a freshly loaded page.

| # | Rule | Example | Priority | Test |
|---|---|---|---|---|
| AC1 | What I type is kept | I type "Interstellar" and the field shows "Interstellar" | High | TC_001 |
| AC2 | Submitting confirms my entry | I submit and see "You entered: Interstellar" | High | TC_002 |
| AC3 | The hint gives way to my text | Once I type, the grey hint disappears | Medium | TC_003 |
| AC4 | I can add to existing text | "Avengers" becomes "Avengers Endgame" | High | TC_004 |
| AC5 | I can move on with the keyboard | I press Tab, leave the field and see "Current value: Avengers Endgame" | Medium | TC_005 |
| AC6 | A filled-in value can be read back | "Read Value" shows "Value: The Matrix" | High | TC_006 |
| AC8 | A disabled field cannot be used | The field is unavailable to me | High | TC_008 |
| AC9 | A read-only field cannot be changed | I cannot edit it | High | TC_009 |
| AC10 | A read-only value can still be read | The value is visible and not empty | Medium | TC_010 |
| AC12 | Reloading starts over | My changes are undone and the original values return | Low | TC_012 |

## Example scenario
```gherkin
Scenario: Adding to a movie title
  Given the field already contains "Avengers"
  When I add " Endgame" at the end
  Then the field contains "Avengers Endgame"
```

## Definition of Done
- All 10 criteria have an automated test that has been run.
- Results are shared in plain language: passed, failed or not run.
- Any difference between this story and the real page is discussed, not silently adjusted.

## Technical notes
Tests use Playwright with `@playwright/test`, in headless Chromium. Selectors and implementation rules are in `prompt_input_fields_mcp.md`. The page has not yet been checked against this story.
