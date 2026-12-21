# QA-Driven-LangGraph-MCP-Playwright

# qa-orchestrator

LangGraph orchestrator that reads Jira Cloud items from project `AIT` with label `test`,
creates versioned Playwright tests, executes them, and generates an HTML metrics report.

## Structure

```text
qa-orchestrator/
├── langgraph.json
├── mcp_servers.json
├── package.json
├── suites/v0.x.y/
│   ├── AIT-123.spec.ts
│   ├── manifest.json
│   └── generated/
│       ├── AIT-123.spec.ts
│       └── manifest.json
├── results/v0.x.y/<timestamp>/
├── reports/v0.x.y/report.html
└── src/qa_orchestrator/
```

The `generated/` folder is created by `build_metrics_report` after a 100% pass run.
The manual flow selects a generated version and executes that folder.

## Full flow

```text
analyze_jira
→ map_selectors
→ create_playwright_scripts
→ execute_tests
→ check_pass_rate
→ review_scripts + execute_tests (when pass rate is below 100%)
→ build_metrics_report
→ success_message
```

`map_selectors` retrieves the Jira item and uses Playwright MCP to navigate to `BASE_URL`,
collect the accessible snapshot, and map stable DOM selectors.

The HTML report is generated only when every test passes. A failure or skip routes to
`review_scripts`, then the test execution is repeated.

## Manual flow

```text
select_version
→ execute_tests
→ review_scripts + execute_tests (when needed)
→ build_metrics_report
→ optional deploy
```

Only versions containing a `generated/` folder are listed by the manual flow.

## Setup

Prerequisites:

- Python 3.12
- Node.js LTS
- Git

Run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
npm install
npm exec -- playwright install chromium
Copy-Item .env.example .env
```

Use `.\scripts\setup.ps1` for the automated setup.

## Configuration

Create `.env` with:

```text
GEMINI_API_KEY=
JIRA_CLOUD_ID=
JIRA_API_TOKEN=
JIRA_USERNAME=
JIRA_PROJECT=AIT
JIRA_LABEL=test
BASE_URL=https://qaplayground.com/practice/input-fields
API_URL=https://jsonplaceholder.typicode.com/comments
```

## Commands

```powershell
qa-orch full --no-deploy
qa-orch manual
qa-orch versions
qa-orch jira
qa-orch graph --no-open
qa-orch tools
```

## Validation

- Every generated `.spec.ts` is checked with `playwright test --list`.
- The Playwright JSON report drives pass-rate metrics.
- The HTML report contains a pie chart, metrics, and a test-case table with key,
  description, status, and execution time.
