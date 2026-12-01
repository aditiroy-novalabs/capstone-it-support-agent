"""Compare copilot behaviour under the current policy and a proposed one, on fixed cases."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from policy_rlhf.policy_checker import POLICY_FILE
from policy_rlhf.policy_updater import get_proposal, policy_with_rule


CASES_PATH = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "feedback_cases.json"


def outcome(response: dict) -> str:
	if response.get("proposal"):
		return "proposal"
	if (response.get("policy") or {}).get("declined"):
		return "declined"
	if response.get("citations"):
		return "answer:" + ",".join(item["source_id"] for item in response["citations"])
	return "no answer"


def run_cases(policy_path: Path) -> list[dict]:
	from orchestrator.controller import CopilotController

	with CASES_PATH.open(encoding="utf-8") as source:
		dataset = json.load(source)
	controller = CopilotController(policy_path)
	results = []
	for case in dataset["cases"]:
		response = controller.respond(case["input"], dataset["users"][case["user"]])
		got = outcome(response)
		results.append({
			"id": case["id"], "input": case["input"], "expected": case["expected"], "got": got,
			"passed": got == case["expected"] or (case["expected"].startswith("answer:") and got.startswith(case["expected"])),
			"words": len(response["message"].split()), "rules": (response.get("policy") or {}).get("rules", []),
		})
	return results


def compare_proposal(proposal_id: str, policy_path: Path = POLICY_FILE) -> dict:
	"""Run the fixed cases under the current policy and under the policy the proposal would produce."""
	proposal = get_proposal(proposal_id)
	before = run_cases(policy_path)
	with tempfile.TemporaryDirectory() as directory:
		candidate = Path(directory) / "policy.json"
		candidate.write_text(json.dumps(policy_with_rule(proposal["rule"], policy_path)), encoding="utf-8")
		after = run_cases(candidate)
	return {
		"proposal": proposal,
		"rows": [{"before": old, "after": new} for old, new in zip(before, after)],
		"before_passed": sum(item["passed"] for item in before),
		"after_passed": sum(item["passed"] for item in after),
		"cases": len(before),
		"regressions": [new["id"] for old, new in zip(before, after) if old["passed"] and not new["passed"]],
	}
