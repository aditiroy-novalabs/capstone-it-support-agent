"""Deterministic chat and action controller; model output never executes tools."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from agent.escalation_summary import escalation_proposal, queue_name
from agent.knowledge_support import KnowledgeSupportAgent
from agent.memory import project_history
from agent.planner import ActionProposal, WorkflowPlanningAgent
from agent.prompts import DEFAULT_PLANNER_VARIANT, PLANNER_PROMPT_VARIANTS
from agent.triage import TriageAgent, TriageResult
from app.request_context import RequestContext
from knowledge.authorization import DEPARTMENT_SCOPE
from monitoring.context import current_interaction
from monitoring.event_builder import build_event
from monitoring.logging_config import get_event_logger
from policy_rlhf.policy_checker import POLICY_FILE, answer_style, authorize_action, declined_topic, load_policy
from safety.guardrails import contains_credential, mask_common_pii
from safety.pii_filter import mask_pii
from safety.output_validation import validate_message
from tools.gateway import authorize_proposal, execute_proposal, requested_workflow_denial
from tools.tool_escalate import submit_support_request


IT_TOPICS = ("password reset", "reset my password", "mfa", "vpn", "workday", "software catalog")
SECURITY_SIGNALS = ("suspicious", "compromised", "unexpected mfa", "push fatigue", "hacked")


def is_security_signal(message: str) -> bool:
	"""A possible compromise of the employee's own account, as opposed to a how-to question about security."""
	text = message.casefold()
	about_account = any(token in text for token in IT_TOPICS) or "account" in text
	return about_account and any(token in text for token in SECURITY_SIGNALS)


class CopilotController:
	def __init__(self, policy_path: Path = POLICY_FILE) -> None:
		self._policy_path = policy_path
		self._triage = TriageAgent()
		self._knowledge = KnowledgeSupportAgent()
		self._planner = WorkflowPlanningAgent()
		self._events = get_event_logger()

	def respond(self, message: str, user: dict, history: list[dict] | None = None, planner_variant: str | None = None, use_retrieval: bool = True) -> dict:
		context = RequestContext.from_authenticated_session(user)
		started = perf_counter()
		current_interaction.set(context.interaction_id)
		self._events.write(build_event("request_started", "controller", "success", context.interaction_id))
		message = message.strip()[:4000]
		if not message:
			return {"message": "Enter a question or supported transaction request.", "citations": [], "proposal": None, "status": "needs_details"}
		if contains_credential(message):
			self._events.write(build_event("safety_blocked", "controller", "blocked", context.interaction_id, "credential_in_chat"))
			return {"message": "Do not enter passwords, MFA codes, recovery codes, or tokens in chat. Use the approved sign-in or recovery process.", "citations": [], "proposal": None, "status": "blocked"}
		if is_security_signal(message):
			# Possible compromise stops ordinary automation: no triage, planning or answer, just the security route.
			result = self._escalate_security(message, user, context)
			self._events.write(build_event(
				"response_delivered", "controller", "success", context.interaction_id, "completed", int((perf_counter() - started) * 1000), "request",
			))
			return result
		triage = self._triage.classify(message)
		history = project_history(history or [])
		if planner_variant in PLANNER_PROMPT_VARIANTS and planner_variant != DEFAULT_PLANNER_VARIANT:
			# Prompt-comparison demo: a non-default variant plans a single step and ignores memory.
			trace = self._planner.plan(message, PLANNER_PROMPT_VARIANTS[planner_variant])
		else:
			planner_variant = DEFAULT_PLANNER_VARIANT
			trace = self._planner.plan_steps(message, history)
		steps = trace.steps or ((trace.proposal,) if trace.proposal else ())
		result = self._route(message, user, history, context, triage, steps, started, use_retrieval)
		self._events.write(build_event(
			"response_delivered", "controller", "success" if result.get("validated", True) else "blocked",
			context.interaction_id, "completed", int((perf_counter() - started) * 1000), "request",
		))
		return {
			**result,
			"triage": asdict(triage),
			"planner": {"variant": planner_variant, "raw": trace.raw, "outcome": trace.outcome},
			"memory": {"messages": len(history)},
		}

	def _route(self, message: str, user: dict, history: list[dict], context: RequestContext, triage: TriageResult, steps: tuple[ActionProposal, ...], started: float, use_retrieval: bool = True) -> dict:
		if steps:
			for proposal in steps:
				denial = authorize_proposal(proposal, user)
				if denial:
					self._events.write(build_event("safety_blocked", "policy", "blocked", context.interaction_id, "department_scope_denied"))
					return {"message": denial, "citations": [], "proposal": None, "status": "denied"}
			if len(steps) == 1:
				text = "I can prepare this fixture-backed demo action. Review the target and confirm before it runs."
			else:
				text = (
					f"I planned {len(steps)} steps for this request. Each step needs your confirmation and they run in order; "
					"if a step fails, the remaining steps are not run."
				)
			return {
				"message": text, "citations": [], "proposal": asdict(steps[0]), "plan": [asdict(step) for step in steps],
				"status": "proposal" if len(steps) == 1 else "plan",
			}
		workflow_denial = requested_workflow_denial(message, user)
		if workflow_denial:
			return {"message": workflow_denial, "citations": [], "proposal": None, "status": "denied"}
		lower_message = message.casefold()
		is_employee_transfer_question = "transfer" in lower_message and any(
			term in lower_message for term in ("employee", "team", "department", "workday")
		)
		if is_employee_transfer_question and context.department not in {"HR", "CXO"}:
			return {
				"message": (
					f"Employee transfers are HR/Workday guidance and are not in the knowledge scope for the "
					f"{context.role} role in {context.department}. Please contact HR for the approved transfer process."
				),
				"citations": [],
				"proposal": None,
				"status": "scope_refusal",
			}
		if triage.route == "workflow":
			return {"message": "I could not identify a supported transaction and its required record references. Include the exact synthetic IDs shown in the demo data and try again.", "citations": [], "proposal": None, "status": "needs_details"}
		try:
			policy = load_policy(self._policy_path)
		except (OSError, ValueError):
			policy = None
		policy_note = {"version": policy.version, "rules": []} if policy else None
		if rule := declined_topic(policy, message):
			policy_note.update({"rules": [rule["id"]], "declined": True})
			return {"message": rule["message"], "citations": [], "proposal": None, "policy": policy_note, "status": "declined_by_policy"}
		style = answer_style(policy)
		max_words = style["max_words"] if style and use_retrieval else None
		if max_words:
			policy_note["rules"].append(style["id"])
		if any(token in lower_message for token in IT_TOPICS):
			answer = self._knowledge.answer(message, context.department, context.role, history, use_retrieval, max_words)
			if use_retrieval and not answer["citations"]:
				answer = {"message": "I couldn't find approved guidance for this right now. For password, MFA, VPN or sign-in problems, use your organization's IT self-service portal or contact the IT service desk; report suspected compromise to the security team. This demo cannot check account or recovery-system state.", "citations": []}
			text, citations, valid = validate_message(answer["message"], answer["citations"])
			result = {"message": mask_pii(mask_common_pii(text)), "citations": citations, "proposal": None, "validated": valid, "retrieval": use_retrieval, "policy": policy_note, "status": "answered" if citations else "no_evidence"}
			return self._offer_escalation(result, message, triage, "technical_support", context)
		answer = self._knowledge.answer(message, context.department, context.role, history, use_retrieval, max_words)
		self._events.write(build_event("retrieval_completed", "knowledge", "success" if answer["citations"] else "no_hit", context.interaction_id))
		text, citations, valid = validate_message(answer["message"], answer["citations"])
		result = {**answer, "message": mask_pii(mask_common_pii(text)), "citations": citations, "proposal": None, "validated": valid, "retrieval": use_retrieval, "policy": policy_note, "status": "answered" if citations else "no_evidence"}
		return self._offer_escalation(result, message, triage, "employee_support", context)

	def _offer_escalation(self, result: dict, message: str, triage: TriageResult, category: str, context: RequestContext) -> dict:
		"""Offer, never file, a service desk ticket when no approved answer was found for a real question."""
		if result["status"] == "no_evidence" and result.get("retrieval") and triage.intent != "clarification" and len(message.split()) >= 3:
			searched = [f"KB-{scope.upper()}" for scope in DEPARTMENT_SCOPE.get(context.department, ()) if scope not in {"shared", "CXO"}]
			result["escalation_offer"] = asdict(escalation_proposal(category, "no_answer", message, searched))
		return result

	def _escalate_security(self, message: str, user: dict, context: RequestContext) -> dict:
		"""Possible account compromise is escalated straight away; the employee is told and given the reference."""
		warning = "Stop routine troubleshooting, do not approve MFA prompts you did not start, and do not share passwords, MFA codes or recovery secrets here."
		proposal = escalation_proposal("security", "security_signal", message)
		allowed, _ = authorize_action(proposal.system, proposal.tool, user, confirmed=True)
		result = submit_support_request(**proposal.arguments) if allowed else {"ok": False}
		self._events.write(build_event(
			"tool_completed", "mcp", "success" if result.get("ok") else "failed", context.interaction_id,
			"action_confirmed" if result.get("ok") else "mcp_failed", stage="tool",
		))
		if result.get("ok"):
			text = f"This may involve account security, so I have escalated it to the security team (reference {result['reference']}; demo queue, no live handoff). {warning}"
			return {"message": text, "citations": [], "proposal": None, "status": "security_escalation", "escalation": {"reference": result["reference"], "queue": queue_name("security")}}
		text = f"This may involve account security. I could not submit an escalation automatically, so contact your organization's security team using its approved channel now. {warning}"
		return {"message": text, "citations": [], "proposal": None, "status": "security_escalation", "escalation": None}

	def execute(self, proposal_data: dict, user: dict, confirmed: bool = False) -> dict:
		proposal = ActionProposal(**proposal_data)
		if not confirmed:
			self._events.write(build_event("safety_blocked", "policy", "blocked", reason_code="action_cancelled"))
			return {"ok": False, "message": "Explicit confirmation is required; no action was executed."}
		denial = authorize_proposal(proposal, user)
		if denial:
			return {"ok": False, "message": denial}
		allowed, reason = authorize_action(proposal.system, proposal.tool, user, confirmed=True)
		if not allowed:
			return {"ok": False, "message": f"The action was blocked by policy ({reason}); no action was executed."}
		started = perf_counter()
		try:
			result = execute_proposal(proposal, user)
		except Exception:
			self._events.write(build_event("tool_failed", "mcp", "unknown", reason_code="mcp_failed", duration_ms=int((perf_counter() - started) * 1000), stage="tool"))
			offer = None if proposal.tool.startswith("create_") else asdict(escalation_proposal("technical_support", "action_failed", failed_action=proposal.tool))
			return {"ok": False, "message": "The demo system did not return a confirmed outcome. Check system status before retrying; no success is assumed.", "escalation_offer": offer}
		self._events.write(build_event(
			"tool_completed", "mcp", "success" if result.get("ok") else "failed",
			reason_code="action_confirmed" if result.get("ok") else "mcp_failed", duration_ms=int((perf_counter() - started) * 1000), stage="tool",
		))
		if result.get("status") == "submitted_mock":
			queue = queue_name(proposal.arguments.get("category", ""))
			message = f"Escalated to the {queue}. Reference: {result['reference']}. This is a demo queue; no live handoff occurred."
			return {"ok": True, "message": message}
		if result.get("ok"):
			return {"ok": True, "message": f"Demo transaction completed ({result.get('status', 'success')})."}
		offer = None if proposal.tool.startswith("create_") else asdict(escalation_proposal("technical_support", "action_failed", failed_action=proposal.tool))
		reasons = {
			"not_authorized": "The system denied this action for the authenticated role.",
			"business_check_failed": "The records do not meet the required customer and owner checks; nothing was changed.",
			"record_not_found": "A required synthetic record was not found; nothing was changed.",
			"period_prerequisite_failed": "The reporting period state or close checklist does not permit this operation.",
			"payment_or_eligibility_check_failed": "The quote is not approved and paid; no order was created.",
			"reporting_cycle": "That manager change would create a reporting cycle; nothing was changed.",
			"invalid_escalation_request": "The manager review request could not be prepared.",
		}
		return {"ok": False, "message": reasons.get(result.get("reason"), "The demo system did not complete the action. No success is assumed."), "escalation_offer": offer}