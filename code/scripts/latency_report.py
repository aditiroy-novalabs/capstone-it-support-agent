"""Summarise latency by stage and errors by cause from the runtime event log."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = CODE_ROOT / "logs" / "copilot-runtime.jsonl"
STAGE_ORDER = ("request", "triage", "planning", "embedding", "retrieval", "answer_drafting", "tool")
ERROR_TYPES = {"dependency_failed", "tool_failed"}


def read_events(path: Path, since: datetime | None) -> list[dict]:
	events = []
	for file in sorted(path.parent.glob(path.name + "*"), reverse=True):
		with file.open(encoding="utf-8") as source:
			for line in source:
				try:
					event = json.loads(line)
				except json.JSONDecodeError:
					continue
				if since is None or datetime.fromisoformat(event["timestamp"]) >= since:
					events.append(event)
	return events


def percentile(values: list[int], fraction: float) -> int:
	ordered = sorted(values)
	return ordered[min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))]


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--since-minutes", type=int, help="Only include events from the last N minutes")
	arguments = parser.parse_args()
	since = datetime.now(timezone.utc) - timedelta(minutes=arguments.since_minutes) if arguments.since_minutes else None
	events = read_events(LOG_PATH, since)
	if not events:
		print("No events in the selected period.")
		sys.exit(0)

	durations = defaultdict(list)
	for event in events:
		if "duration_ms" in event and event["event_type"] not in ERROR_TYPES:
			durations[event.get("stage", "request")].append(event["duration_ms"])
	print(f"Events: {len(events)}, requests: {sum(item['event_type'] == 'request_started' for item in events)}\n")
	print("## Latency by stage\n\n| Stage | Count | p50 (ms) | p95 (ms) | Max (ms) |\n|---|---:|---:|---:|---:|")
	for stage in sorted(durations, key=lambda name: STAGE_ORDER.index(name) if name in STAGE_ORDER else 99):
		values = durations[stage]
		print(f"| {stage} | {len(values)} | {percentile(values, 0.5)} | {percentile(values, 0.95)} | {max(values)} |")

	errors = Counter(
		(item["event_type"], item["component"], item.get("stage", "-"), item.get("reason_code", "-"), item["outcome"])
		for item in events if item["event_type"] in ERROR_TYPES or (item["event_type"] == "tool_completed" and item["outcome"] != "success")
	)
	blocked = Counter(item.get("reason_code", "-") for item in events if item["event_type"] == "safety_blocked")
	print("\n## Errors\n\n| Event | Component | Stage | Reason | Outcome | Count |\n|---|---|---|---|---|---:|")
	for (event_type, component, stage, reason, outcome), count in errors.most_common():
		print(f"| {event_type} | {component} | {stage} | {reason} | {outcome} | {count} |")
	if not errors:
		print("| none | | | | | 0 |")
	print("\n## Requests blocked by safety or policy checks\n\n| Reason | Count |\n|---|---:|")
	for reason, count in blocked.most_common():
		print(f"| {reason} | {count} |")
	if not blocked:
		print("| none | 0 |")


if __name__ == "__main__":
	main()
