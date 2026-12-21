# User Story: Reliable list of comments

## Story
**As a** consumer of the comments service,
**I want** to receive the complete list of comments with their authors' e-mails,
**so that** I can trust the data and find a specific person.

## Business value
If the service is down, returns incomplete records or matches the wrong e-mail, whatever depends on it shows wrong information. Automated checks detect this early.

## Scope
**In:** reading the list of comments (`GET /comments`).
**Out:** creating, changing or deleting comments, login, performance and security.

## Acceptance criteria
| # | Rule | Example | Priority | Test |
|---|---|---|---|---|
| AC1 | The service answers correctly | A request succeeds (200) and returns JSON | Smoke | TC-01 |
| AC2 | Every comment is complete | Each has postId, id, name, email and body | Smoke | TC-02 |
| AC3 | A known person can be found | "Nikita@garfield.biz" is in the list | Smoke | TC-03 |
| AC4 | The list is complete | Exactly 500 comments | Regression | TC-04 |
| AC5 | Unknown people are not listed | "naoexiste@teste.com" is absent | Negative | TC-05 |
| AC6 | E-mail matching respects capitals | "nikita@garfield.biz" is absent | Negative | TC-06 |

## Example scenario
```gherkin
Scenario: Finding a known person
  Given the list of comments is available
  When I look for "Nikita@garfield.biz"
  Then at least one comment has exactly that e-mail
```

## Definition of Done
- All 6 criteria have an automated test that has been run.
- Results are shared as passed, failed or not run.
- Differences between this story and the real service are discussed, not silently adjusted.

## To confirm together
- **AC4:** is "exactly 500" a business rule, or only true of today's test data?
- **AC6:** e-mail addresses are often treated as case-insensitive. Should capitals really matter?

## Technical notes (for test generation)
- Base URL `${API_URL}`, assumed to be `https://jsonplaceholder.typicode.com`. Header `Accept: application/json`.
- Playwright with `@playwright/test`, in one `comments_api.spec.ts` file.
- One test per criterion, tagged with its ID, `api`, and `smoke`, `regression` or `negative`.
- `Content-Type` must *contain* `application/json`.
- TC-03, TC-05 and TC-06 compare e-mails exactly. TC-05 and TC-06 must first confirm the list is not empty, otherwise they pass with no data.
- The request fixture calls the API directly. Expected values are never changed to make a test pass.
