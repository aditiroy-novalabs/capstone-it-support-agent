"""Local rotating JSONL runtime sink configuration."""

from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from monitoring.context import current_interaction
from monitoring.event_builder import build_event, validate_event


class EventLogger:
	def __init__(self, path: Path | None = None):
		self.path = path or Path(__file__).resolve().parents[1] / "logs" / "copilot-runtime.jsonl"
		self.path.parent.mkdir(parents=True, exist_ok=True)
		self._logger = logging.getLogger(f"copilot-events-{self.path.resolve()}")
		self._logger.setLevel(logging.INFO)
		if not self._logger.handlers:
			handler = RotatingFileHandler(self.path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
			handler.setFormatter(logging.Formatter("%(message)s"))
			self._logger.addHandler(handler)
			self._logger.propagate = False

	def write(self, event: dict) -> None:
		if validate_event(event):
			self._logger.info(json.dumps(event, separators=(",", ":")))


def get_event_logger() -> EventLogger:
	return EventLogger()


def log_event(event_type: str, component: str, outcome: str, reason_code: str | None = None, duration_ms: int | None = None, stage: str | None = None) -> None:
	"""Write an event for the current request; logging problems never break the request itself."""
	try:
		get_event_logger().write(build_event(event_type, component, outcome, current_interaction.get(), reason_code, duration_ms, stage))
	except Exception:
		pass