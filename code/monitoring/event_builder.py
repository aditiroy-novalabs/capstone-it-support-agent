"""Allowlisted event construction, schema validation, and redaction."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4


EVENT_TYPES = {
	"request_started", "response_delivered", "safety_blocked", "retrieval_completed",
	"tool_completed", "tool_failed", "feedback_submitted", "dependency_failed", "model_completed",
}
COMPONENTS = {"ui", "controller", "agent", "knowledge", "mcp", "policy", "evaluation"}
OUTCOMES = {"success", "blocked", "failed", "timeout", "unknown", "no_hit"}
ALLOWED_REASONS = {
	"credential_in_chat", "department_scope_denied", "policy_unavailable", "mcp_failed",
	"model_unavailable", "no_evidence", "action_confirmed", "action_cancelled", "completed",
	"index_unavailable", "unexpected_error",
}
# Which part of the request an event or latency measurement belongs to.
STAGES = {"triage", "planning", "query_rewrite", "answer_drafting", "embedding", "retrieval", "tool", "request"}


def build_event(event_type: str, component: str, outcome: str, interaction_id: str | None = None, reason_code: str | None = None, duration_ms: int | None = None, stage: str | None = None) -> dict:
	if event_type not in EVENT_TYPES or component not in COMPONENTS or outcome not in OUTCOMES or (stage is not None and stage not in STAGES):
		raise ValueError("Event includes a field outside the operational allowlist")
	if reason_code is not None and reason_code not in ALLOWED_REASONS:
		reason_code = "completed"
	if duration_ms is not None and duration_ms < 0:
		raise ValueError("duration_ms must not be negative")
	event = {
		"schema_version": "1",
		"timestamp": datetime.now(timezone.utc).isoformat(),
		"event_id": uuid4().hex,
		"interaction_id": interaction_id or uuid4().hex,
		"event_type": event_type,
		"component": component,
		"outcome": outcome,
	}
	if reason_code:
		event["reason_code"] = reason_code
	if duration_ms is not None:
		event["duration_ms"] = duration_ms
	if stage is not None:
		event["stage"] = stage
	return event


def validate_event(event: dict) -> bool:
	allowed = {"schema_version", "timestamp", "event_id", "interaction_id", "event_type", "component", "outcome", "reason_code", "duration_ms", "stage"}
	return (
		isinstance(event, dict)
		and set(event).issubset(allowed)
		and {"schema_version", "timestamp", "event_id", "interaction_id", "event_type", "component", "outcome"}.issubset(event)
		and event["schema_version"] == "1"
		and event["event_type"] in EVENT_TYPES
		and event["component"] in COMPONENTS
		and event["outcome"] in OUTCOMES
		and ("reason_code" not in event or event["reason_code"] in ALLOWED_REASONS)
		and ("stage" not in event or event["stage"] in STAGES)
	)