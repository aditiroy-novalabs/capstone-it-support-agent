"""Load versioned policy JSON and enforce non-overridable action controls."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from config.settings import CODE_ROOT
from monitoring.logging_config import log_event


POLICY_FILE = CODE_ROOT / "data" / "policy" / "policy.json"
SYSTEMS = {"Finance": {"erp"}, "HR": {"hrms"}, "Sales": {"salesforce"}, "CXO": {"erp", "hrms", "salesforce"}}
DOMAIN_ROLES = {
	"Finance": {"Finance Analyst", "Finance Manager"},
	"HR": {"HR Specialist", "HR Manager"},
	"Sales": {"Sales Representative", "Sales Manager"},
}


@dataclass(frozen=True)
class Policy:
	version: str
	rules: tuple[dict[str, Any], ...]


def load_policy(path: Path = POLICY_FILE) -> Policy:
	with path.open(encoding="utf-8") as source:
		data = json.load(source)
	if data.get("schema_version") != 1 or data.get("approved") is not True:
		raise ValueError("Policy missing approval or supported schema")
	version = data.get("policy_version")
	rules = data.get("rules")
	if not isinstance(version, str) or not version or not isinstance(rules, list):
		raise ValueError("Invalid policy structure")
	for rule in rules:
		_validate_rule(rule)
	return Policy(version, tuple(rules))


# Feedback-derived rules may only tighten behaviour (decline a topic) or shape presentation (answer length).
# They cannot grant access, relax authorization, or change any safety control.
RULE_TYPES = {"action", "decline_topic", "answer_style"}
MAX_TOPIC_TERMS = 5
ANSWER_WORD_LIMITS = (60, 300)


def _validate_rule(rule: object) -> None:
	if not isinstance(rule, dict) or rule.get("type", "action") not in RULE_TYPES:
		raise ValueError("Invalid policy rule")
	kind = rule.get("type", "action")
	if kind == "action" and rule.get("decision") not in {"allow", "deny"}:
		raise ValueError("Invalid action rule")
	if kind != "action" and not (isinstance(rule.get("id"), str) and rule["id"]):
		raise ValueError("Feedback-derived rules need an id")
	if kind == "decline_topic":
		terms = rule.get("terms")
		if (
			not isinstance(terms, list) or not 1 <= len(terms) <= MAX_TOPIC_TERMS
			or not all(isinstance(term, str) and re.fullmatch(r"[a-z][a-z -]{2,40}", term) for term in terms)
			or not isinstance(rule.get("message"), str) or not 10 <= len(rule["message"]) <= 400
		):
			raise ValueError("Invalid decline_topic rule")
	if kind == "answer_style":
		max_words = rule.get("max_words")
		if not isinstance(max_words, int) or not ANSWER_WORD_LIMITS[0] <= max_words <= ANSWER_WORD_LIMITS[1]:
			raise ValueError("Invalid answer_style rule")


def declined_topic(policy: Policy | None, message: str) -> dict | None:
	"""Return the first decline_topic rule whose term appears in the message as a whole word."""
	text = message.casefold()
	for rule in policy.rules if policy else ():
		if rule.get("type") == "decline_topic" and any(
			re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text) for term in rule["terms"]
		):
			return rule
	return None


def answer_style(policy: Policy | None) -> dict | None:
	return next((rule for rule in policy.rules if rule.get("type") == "answer_style"), None) if policy else None


def authorize_action(system: str, tool: str, user: dict, confirmed: bool, path: Path = POLICY_FILE) -> tuple[bool, str]:
	try:
		policy = load_policy(path)
	except (OSError, json.JSONDecodeError, ValueError):
		log_event("dependency_failed", "policy", "failed", "policy_unavailable")
		return False, "policy_unavailable"
	if not isinstance(user.get("role"), str) or not user["role"]:
		return False, "role_scope_denied"
	department = user.get("department")
	if tool in {"create_manager_escalation", "create_support_escalation"}:
		allowed_departments = {"Sales", "CXO"} if tool == "create_manager_escalation" else {"Finance", "HR", "Sales", "CXO"}
		if system != "support" or department not in allowed_departments:
			return False, "department_scope_denied"
	elif system not in SYSTEMS.get(department, set()):
		return False, "department_scope_denied"
	if department in DOMAIN_ROLES and user.get("role") not in DOMAIN_ROLES[department]:
		return False, "role_scope_denied"
	if system == "erp" and tool == "erp_reporting_period" and department != "CXO":
		if department != "Finance" or user.get("role") != "Finance Manager":
			return False, "role_scope_denied"
	if tool not in {"associate_lead_opportunity", "convert_quote_to_order", "erp_reporting_period", "erp_generate_balance_sheet", "hrms_change_employee_manager", "create_manager_escalation", "create_support_escalation"}:
		return False, "tool_not_allowlisted"
	if tool != "erp_generate_balance_sheet" and not confirmed:
		return False, "confirmation_required"
	for rule in policy.rules:
		if rule.get("type", "action") == "action" and rule.get("intent") == tool and rule.get("decision") == "deny":
			return False, str(rule.get("reason_code", "policy_denied"))
	return True, "allowed"