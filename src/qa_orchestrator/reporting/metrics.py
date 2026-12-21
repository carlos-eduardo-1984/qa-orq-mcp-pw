"""Convert the Playwright JSON report into case and requirement metrics."""
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

KEY_RE = re.compile(r"([A-Z][A-Z0-9]+-\d+)", re.I)


def _status(value: str) -> str:
    return {
        "passed": "PASS",
        "failed": "FAIL",
        "timedout": "FAIL",
        "interrupted": "FAIL",
        "skipped": "SKIP",
    }.get(value.lower(), "FAIL")


def _walk_suites(suites: list[dict], parent_key: str = "") -> list[dict]:
    tests = []
    for suite in suites:
        suite_key = parent_key
        match = KEY_RE.search(suite.get("title", ""))
        if match:
            suite_key = match.group(1).upper()
        tests.extend(_walk_suites(suite.get("suites", []), suite_key))
        for spec in suite.get("specs", []):
            spec_title = spec.get("title", "")
            match = KEY_RE.search(spec_title)
            key = (match.group(1).upper() if match else suite_key) or "NO-REQUIREMENT"
            description = spec_title
            for test in spec.get("tests", []):
                results = test.get("results", [])
                result = results[-1] if results else {}
                tests.append(
                    {
                        "key": key,
                        "description": description,
                        "name": spec_title,
                        "status": _status(result.get("status", "failed")),
                        "seconds": round(result.get("duration", 0) / 1000, 3),
                        "message": (
                            result.get("error", {}).get("message", "")
                            if isinstance(result.get("error"), dict)
                            else ""
                        ).strip(),
                        "start_time": result.get("startTime", ""),
                        "project": test.get("projectName", ""),
                    }
                )
    return tests


def compute_metrics(report_json: str, summaries: dict[str, str] | None = None) -> dict:
    summaries = summaries or {}
    report = json.loads(Path(report_json).read_text(encoding="utf-8"))
    tests = _walk_suites(report.get("suites", []))

    status = defaultdict(int)
    for test in tests:
        status[test["status"]] += 1

    by_req: dict[str, dict] = {}
    for test in tests:
        key = test["key"]
        req = by_req.setdefault(
            key,
            {
                "key": key,
                "summary": summaries.get(key, ""),
                "total": 0,
                "pass": 0,
                "fail": 0,
                "skip": 0,
                "seconds": 0.0,
                "failures": [],
            },
        )
        req["total"] += 1
        req[test["status"].lower()] += 1
        req["seconds"] = round(req["seconds"] + test["seconds"], 3)
        if test["status"] == "FAIL":
            req["failures"].append(
                {
                    "test": test["description"],
                    "message": test["message"],
                    "seconds": test["seconds"],
                }
            )
    for req in by_req.values():
        req["pass_rate"] = round(100 * req["pass"] / req["total"], 1)

    total = len(tests)
    starts = [t["start_time"] for t in tests if t["start_time"]]
    return {
        "suite": "Playwright",
        "start": min(starts) if starts else datetime.now().isoformat(),
        "total": total,
        "status": {
            "PASS": status["PASS"],
            "FAIL": status["FAIL"],
            "SKIP": status["SKIP"],
        },
        "pass_rate": round(100 * status["PASS"] / total, 1) if total else 0.0,
        "total_seconds": round(sum(t["seconds"] for t in tests), 2),
        "avg_seconds": round(sum(t["seconds"] for t in tests) / total, 2) if total else 0.0,
        "slowest": sorted(tests, key=lambda t: -t["seconds"])[:5],
        "tests": tests,
        "requirements": sorted(by_req.values(), key=lambda r: r["key"]),
    }
