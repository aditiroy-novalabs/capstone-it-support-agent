"""Export allowlisted validated event records, never arbitrary runtime payloads."""

from __future__ import annotations

import json
from pathlib import Path

from monitoring.event_builder import validate_event


def export_events(source: Path, destination: Path) -> int:
	valid_events = []
	with source.open(encoding="utf-8") as input_file:
		for line in input_file:
			try:
				event = json.loads(line)
			except json.JSONDecodeError:
				continue
			if validate_event(event):
				valid_events.append(event)
	if not valid_events:
		raise ValueError("No schema-valid operational events to export")
	destination.parent.mkdir(parents=True, exist_ok=True)
	with destination.open("w", encoding="utf-8") as output_file:
		for event in valid_events:
			output_file.write(json.dumps(event, separators=(",", ":")) + "\n")
	return len(valid_events)