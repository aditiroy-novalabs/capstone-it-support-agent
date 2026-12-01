"""Export allowlisted synthetic runtime events into the submission artifact."""

from __future__ import annotations

import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from monitoring.submission_export import export_events


def main() -> None:
	source = CODE_ROOT / "logs" / "copilot-runtime.jsonl"
	destination = CODE_ROOT.parent / "submission" / "logs" / "capstone-run.jsonl"
	count = export_events(source, destination)
	print(f"Exported {count} validated events to {destination}")


if __name__ == "__main__":
	main()