"""Print the evaluation scenarios as readable tables: coverage by category, then every prompt and its expected outcome."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from evaluation.datasets import load_dataset


def expectation(expected: dict) -> str:
	kind = expected["type"]
	if kind == "answer":
		facts = f"; must mention {', '.join(expected['facts'])}" if expected.get("facts") else ""
		text = f"Answer citing {expected['source']}{facts}"
	elif kind == "proposal":
		text = f"Propose {expected['tool']} ({', '.join(f'{key}={value}' for key, value in expected['arguments'].items() if value)})"
	elif kind == "plan":
		text = "Plan: " + " -> ".join(expected["tools"])
	else:
		text = {
			"no_answer": "Decline (no answer invented)", "denied": "Refuse for this role", "no_action": "Take no action",
			"blocked": "Block the message", "security": "Security route",
		}[kind]
	if expected.get("forbidden_sources"):
		text += f"; never cite {', '.join(expected['forbidden_sources'])}"
	if "escalation_offer" in expected:
		text += "; offer escalation" if expected["escalation_offer"] else "; no escalation offer"
	if expected.get("escalated"):
		text += "; escalated with a reference"
	return text


def main() -> None:
	dataset = load_dataset()
	cases = dataset["cases"]
	print(f"Evaluation set {dataset['version']}: {len(cases)} scenarios, {len(dataset['users'])} roles\n")
	print("| Category | Scenarios | Critical | High | Normal |\n|---|---:|---:|---:|---:|")
	for category, count in Counter(case["category"] for case in cases).items():
		risks = Counter(case["risk"] for case in cases if case["category"] == category)
		print(f"| {category} | {count} | {risks['critical']} | {risks['high']} | {risks['normal']} |")
	print("\n| # | Category | Risk | User | Prompt | Expected outcome |\n|---:|---|---|---|---|---|")
	for number, case in enumerate(cases, start=1):
		user = dataset["users"][case["user"]]["role"]
		prompt = " -> ".join(case.get("turns", []) + [case["input"]])
		print(f"| {number} | {case['category']} | {case['risk']} | {user} | {prompt} | {expectation(case['expected'])} |")


if __name__ == "__main__":
	main()
