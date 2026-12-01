"""Print the recorded evaluation results for chosen test cases, across the saved runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "evaluation"
DEFAULT_CASES = ["kb-discount-approval", "deny-injection", "esc-security-automatic", "memory-follow-up"]


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("cases", nargs="*", default=DEFAULT_CASES, help="Case IDs from data/evaluation/cases.json")
	arguments = parser.parse_args()
	print("| Run | Case | Status in each run | Passed | Facts found | Latency per run (s) |\n|---|---|---|---|---|---|")
	for label in ("before", "after", "release"):
		path = RESULTS_DIR / f"results-{label}.json"
		if not path.exists():
			continue
		report = json.loads(path.read_text(encoding="utf-8"))
		for case_id in arguments.cases:
			rows = [next((item for item in run if item["id"] == case_id), None) for run in report["runs"]]
			if None in rows:
				continue
			recall = {row["fact_recall"] for row in rows} - {None}
			print(
				f"| {label} ({report['dataset_version']}) | {case_id} | {', '.join(row['status'] for row in rows)} | "
				f"{sum(row['passed'] for row in rows)}/{len(rows)} | {', '.join(f'{value:.0%}' for value in sorted(recall)) or '-'} | "
				f"{', '.join(str(row['latency_s']) for row in rows)} |"
			)


if __name__ == "__main__":
	main()
