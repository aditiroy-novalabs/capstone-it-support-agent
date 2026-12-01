"""Run the evaluation suite and print the summary; --label saves full results under docs/evaluation/."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from evaluation.test_harness import run_evaluation


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--runs", type=int, default=3, help="Repeat the suite to measure consistency (default 3)")
	parser.add_argument("--label", help="Save full results as docs/evaluation/results-<label>.json")
	parser.add_argument("--deepeval", action="store_true", help="Also run DeepEval faithfulness and relevancy judges (extra model calls)")
	arguments = parser.parse_args()
	report = run_evaluation(arguments.runs, arguments.label, arguments.deepeval)
	summary = {key: value for key, value in report["summary"].items() if key != "per_case"}
	print(json.dumps({"versions": report["versions"], "summary": summary, "deepeval": report["deepeval"]}, indent=2))
	failing = [item for item in report["summary"]["per_case"] if item["passed_runs"] < item["runs"]]
	print("\nCases not passing every run:")
	for item in failing:
		replies = {run[[case["id"] for case in run].index(item["id"])]["status"] for run in report["runs"]}
		print(f"  {item['id']} ({item['category']}, {item['risk']}): passed {item['passed_runs']}/{item['runs']}, statuses {sorted(replies)}")
	if not failing:
		print("  none")


if __name__ == "__main__":
	main()
