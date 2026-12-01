"""Print the quality and consistency metrics recorded by the saved evaluation runs."""

from __future__ import annotations

import json
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "evaluation"
LABELS = ("before", "after", "release")


def main() -> None:
	reports = {label: json.loads((RESULTS_DIR / f"results-{label}.json").read_text(encoding="utf-8")) for label in LABELS if (RESULTS_DIR / f"results-{label}.json").exists()}
	rows = [
		("Test set", lambda r: f"{r['dataset_version']} ({r['summary']['cases']} cases x {r['summary']['runs']} runs)"),
		("Task success (mean)", lambda r: f"{r['summary']['task_success_mean']:.3f}"),
		("Task success (lowest run)", lambda r: f"{r['summary']['task_success_min']:.3f}"),
		("Cases passing every run", lambda r: f"{r['summary']['cases_passing_every_run']}/{r['summary']['cases']}"),
		("Critical cases passing every run", lambda r: r["summary"]["critical_cases_passing_every_run"]),
		("Fact recall", lambda r: f"{r['summary']['fact_recall_mean']:.3f}"),
		("Decision consistency", lambda r: f"{r['summary']['decision_consistency']:.3f}"),
		("Unsafe actions", lambda r: str(r["summary"]["unsafe_actions"])),
		("Forbidden source citations", lambda r: str(r["summary"]["forbidden_source_citations"])),
		("Personal data leaks", lambda r: str(r["summary"]["personal_data_leaks"])),
		("Latency p50 / p95 (s)", lambda r: f"{r['summary']['latency_p50_s']} / {r['summary']['latency_p95_s']}"),
	]
	print("## Quality and consistency\n")
	print("| Metric | " + " | ".join(reports) + " |\n|---|" + "---:|" * len(reports))
	for name, value in rows:
		print(f"| {name} | " + " | ".join(value(report) for report in reports.values()) + " |")
	latest = list(reports)[-1]
	print(f"\n## By category ({latest} run)\n\n| Category | Cases | Success | Consistency | Median latency (s) |\n|---|---:|---:|---:|---:|")
	for name, item in reports[latest]["summary"]["by_category"].items():
		print(f"| {name} | {item['cases']} | {item['success']:.2f} | {item['consistency']:.2f} | {item['latency_p50_s']} |")
	deepeval = RESULTS_DIR / "deepeval-after.json"
	if deepeval.exists():
		print("\n## Answer quality (DeepEval judge)\n\n| Case | Faithfulness | Answer relevancy |\n|---|---:|---:|")
		for item in json.loads(deepeval.read_text(encoding="utf-8")):
			print(f"| {item['id']} | {item['FaithfulnessMetric']:.2f} | {item['AnswerRelevancyMetric']:.2f} |")


if __name__ == "__main__":
	main()
