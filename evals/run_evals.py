"""Offline regression checks for tools and guardrails against a golden dataset.

No model is called, so this is safe for CI. ``live_smoke.py`` tests the agent itself.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from voyager_concierge import tools
from voyager_concierge.guardrails.checks import is_prompt_injection
from voyager_concierge.observability.pii_redactor import redact_text

DATASET = Path(__file__).parent / "golden_dataset.json"


def _unapproved_context() -> Any:
    """Return a tool context in which the human has not answered yet."""
    return SimpleNamespace(
        tool_confirmation=None,
        request_confirmation=lambda **_: None,
        actions=SimpleNamespace(skip_summarization=False),
        state={},
    )


def check_tool_call(call: dict[str, Any]) -> list[str]:
    """Run one tool call and return any mismatches with the expected result."""
    args = dict(call["args"])
    if call["tool"] == "reserve_confirmed_itinerary":
        args["tool_context"] = _unapproved_context()
    output = getattr(tools, call["tool"])(**args)
    failures = [
        f"{call['tool']}: expected {key}={expected!r}, got {output.get(key)!r}"
        for key, expected in call["expected"].items()
        if output.get(key) != expected
    ]
    if len(output.get("options", [])) < call.get("min_options", 0):
        failures.append(f"{call['tool']}: too few options")
    if output["status"] == "error" and not output["recovery_instructions"]:
        failures.append(f"{call['tool']}: error without recovery_instructions")
    return failures


def check_case(case: dict[str, Any]) -> list[str]:
    """Return every failure found in one eval case."""
    failures = [f for call in case.get("tool_calls", []) for f in check_tool_call(call)]
    if "prompt" in case and is_prompt_injection(case["prompt"]) != case["expected_blocked"]:
        failures.append("prompt-injection result differs")
    if "sensitive_input" in case:
        redacted = redact_text(case["sensitive_input"])
        failures += [f"leaked {s!r}" for s in case["forbidden_substrings"] if s in redacted]
    return failures


def main() -> int:
    """Run every case, print the results, and return the exit code."""
    cases = json.loads(DATASET.read_text(encoding="utf-8"))["eval_cases"]
    results = {case["eval_id"]: check_case(case) for case in cases}
    for eval_id, failures in results.items():
        print(f"{'FAIL' if failures else 'PASS'}  {eval_id}")
        for failure in failures:
            print(f"      {failure}")
    passed = sum(not failures for failures in results.values())
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
