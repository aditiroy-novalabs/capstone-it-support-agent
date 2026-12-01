"""Build a privacy-minimized escalation proposal; filing it still goes through the normal action checks."""

from __future__ import annotations

from agent.planner import CONFIRMATIONS, ActionProposal
from policy_rlhf.feedback_collector import topic_terms


QUEUE_NAMES = {"security": "security team", "technical_support": "IT service desk", "employee_support": "service desk"}


def escalation_proposal(category: str, reason: str, question: str = "", sources: list[str] | None = None, failed_action: str = "") -> ActionProposal:
	"""A support ticket carrying why it was raised, a few topic words, sources checked and any failed action.

	The employee's message text, names, IDs and numbers are never included; topic words are PII-masked.
	"""
	arguments = {
		"category": category,
		"reason": reason,
		"topic": ", ".join(topic_terms(question, limit=6)),
		"sources": ", ".join(sorted(set(sources or [])))[:60],
		"failed_action": failed_action,
	}
	return ActionProposal("create_support_escalation", "support", arguments, CONFIRMATIONS["create_support_escalation"])


def queue_name(category: str) -> str:
	return QUEUE_NAMES.get(category, "service desk")
