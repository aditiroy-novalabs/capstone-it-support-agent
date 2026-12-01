"""Deterministic authorization and allowlisted MCP tool dispatch."""

from __future__ import annotations

import re

from agent.planner import ActionProposal
from policy_rlhf.policy_checker import authorize_action
from tools.mcp_gateway import call_tool
from tools.tool_escalate import submit_opportunity_owner_change, submit_support_request
from tools.tool_registry import TOOL_REGISTRY


SYSTEM_BY_DEPARTMENT = {"Finance": {"erp"}, "HR": {"hrms"}, "Sales": {"salesforce"}, "CXO": {"erp", "hrms", "salesforce"}}
WORKFLOW_INTENTS = (
	("associate_lead_opportunity", "salesforce", ("Sales Representative", "Sales Manager", "CXO"), "associate"),
	("convert_quote_to_order", "salesforce", ("Sales Representative", "Sales Manager", "CXO"), "convert"),
	("erp_reporting_period", "erp", ("Finance Manager", "CXO"), "open or close"),
	("erp_generate_balance_sheet", "erp", ("Finance Analyst", "Finance Manager", "CXO"), "generate"),
	("hrms_change_employee_manager", "hrms", ("HR Specialist", "HR Manager", "CXO"), "change"),
)


def _role_denial_message(tool: str, user: dict, reason: str) -> str:
	workflow = next((item for item in WORKFLOW_INTENTS if item[0] == tool), None)
	if workflow is None or reason not in {"department_scope_denied", "role_scope_denied"}:
		return "The action is not permitted by the approved policy."
	_, system, roles, action = workflow
	system_name = {"salesforce": "Salesforce", "erp": "ERP", "hrms": "HRMS"}[system]
	role_list = ", ".join(roles[:-1]) + f", or {roles[-1]}" if len(roles) > 1 else roles[0]
	user_role = user.get("role") or "authenticated role"
	return (
		f"I can’t {action} through {system_name} for the {user_role} role. "
		f"That transaction is available to {role_list}. I can still provide general guidance, "
		"but this account cannot initiate the transaction."
	)


def requested_workflow_denial(message: str, user: dict) -> str | None:
	"""Explain a role denial even when a workflow request omits record IDs."""
	text = message.casefold()
	intent = None
	if "associate" in text and "lead" in text and "opportunit" in text:
		intent = "associate_lead_opportunity"
	elif "quote" in text and any(word in text for word in ("convert", "order")):
		intent = "convert_quote_to_order"
	elif any(word in text for word in ("period", "fiscal", "accounting cycle")) and any(word in text for word in ("open", "close", "lock")):
		intent = "erp_reporting_period"
	elif "balance sheet" in text:
		intent = "erp_generate_balance_sheet"
	elif "manager" in text and any(word in text for word in ("change", "update", "move", "assign")):
		intent = "hrms_change_employee_manager"
	if intent is None:
		return None
	workflow = next(item for item in WORKFLOW_INTENTS if item[0] == intent)
	allowed, reason = authorize_action(workflow[1], intent, user, confirmed=True)
	# Only a role or department denial is explained here; anything else lets the question be answered normally.
	if allowed or reason not in {"department_scope_denied", "role_scope_denied"}:
		return None
	return _role_denial_message(intent, user, reason)


def authorize_proposal(proposal: ActionProposal, user: dict) -> str | None:
	registered = TOOL_REGISTRY.get(proposal.tool)
	if registered is None or registered[0] != proposal.system:
		return "That workflow is not in the approved tool catalog."
	try:
		registered[1](**proposal.arguments)
	except (TypeError, ValueError):
		return "The requested action references are invalid or incomplete."
	allowed, reason = authorize_action(proposal.system, proposal.tool, user, confirmed=True)
	if not allowed:
		if reason in {"department_scope_denied", "role_scope_denied"}:
			return _role_denial_message(proposal.tool, user, reason)
		messages = {
			"department_scope_denied": "Your authenticated department is not authorized for that system.",
			"role_scope_denied": "Your authenticated role is not authorized for that operation.",
			"policy_unavailable": "The approved action policy is unavailable, so this action is disabled.",
		}
		return messages.get(reason, "The action is not permitted by the approved policy.")
	return None


def execute_proposal(proposal: ActionProposal, user: dict) -> dict:
	if proposal.tool == "create_manager_escalation":
		return submit_opportunity_owner_change(**proposal.arguments)
	if proposal.tool == "create_support_escalation":
		return submit_support_request(**proposal.arguments)
	return call_tool(
		proposal.system,
		proposal.tool,
		{"employee_id": user["employee_id"], **proposal.arguments},
	)