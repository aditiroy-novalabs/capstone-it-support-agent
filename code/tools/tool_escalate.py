"""Synthetic manager-queue escalation adapter; no live ticketing integration."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ESCALATIONS_FILE = Path(__file__).resolve().parents[1] / "logs" / "demo-escalations.jsonl"


def submit_opportunity_owner_change(opportunity_id: str, requested_owner_id: str) -> dict:
	"""Create a minimized local mock handoff and return its opaque demo reference."""
	if not opportunity_id.startswith("O-") or not requested_owner_id.isdigit():
		return {"ok": False, "reason": "invalid_escalation_request"}
	ESCALATIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
	reference = f"DEMO-{uuid4().hex[:10].upper()}"
	event = {
		"reference": reference,
		"queue": "sales_manager_review",
		"category": "opportunity_owner_change",
		"opportunity_id": opportunity_id,
		"requested_owner_id": f"****{requested_owner_id[-2:]}",
		"status": "submitted_mock",
		"created_at": datetime.now(timezone.utc).isoformat(),
	}
	with ESCALATIONS_FILE.open("a", encoding="utf-8") as destination:
		destination.write(json.dumps(event, separators=(",", ":")) + "\n")
	return {"ok": True, "status": "submitted_mock", "reference": reference}


def submit_support_request(category: str, reason: str = "user_request", topic: str = "", sources: str = "", failed_action: str = "") -> dict:
	"""File a minimized mock ticket; the summary says why, about what, and what was already tried."""
	if category not in {"employee_support", "security", "technical_support"}:
		return {"ok": False, "reason": "invalid_escalation_request"}
	ESCALATIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
	reference = f"DEMO-{uuid4().hex[:10].upper()}"
	event = {
		"reference": reference,
		"queue": "security_review" if category == "security" else "service_desk_demo",
		"category": category,
		"summary": {"reason": reason, "topic": topic, "sources_checked": sources, "failed_action": failed_action},
		"status": "submitted_mock",
		"created_at": datetime.now(timezone.utc).isoformat(),
	}
	with ESCALATIONS_FILE.open("a", encoding="utf-8") as destination:
		destination.write(json.dumps(event, separators=(",", ":")) + "\n")
	return {"ok": True, "status": "submitted_mock", "reference": reference, "queue": event["queue"]}
