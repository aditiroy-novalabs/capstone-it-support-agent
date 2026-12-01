"""Proposal-only planner for the small allowlisted demo transaction catalogue."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from agent.core_agent import ChatModel, ModelUnavailableError
from agent.prompts import PLANNER_MULTI_STEP_PROMPT, PLANNER_PROMPT
from session.planning import MAX_PLAN_STEPS
from tools.tool_registry import TOOL_REGISTRY


@dataclass(frozen=True)
class ActionProposal:
	tool: str
	system: str
	arguments: dict[str, str]
	confirmation: str


CONFIRMATIONS = {
	"associate_lead_opportunity": "Associate the specified lead with the opportunity",
	"convert_quote_to_order": "Convert the specified eligible, paid quote to a demo order",
	"create_manager_escalation": "Submit a manager review request; this will not change the opportunity owner",
	"create_support_escalation": "Submit a privacy-minimized request to the local demo support queue",
	"erp_generate_balance_sheet": "Generate a demo balance sheet for the specified closed period",
	"erp_reporting_period": "{operation} the specified ERP reporting period",
	"hrms_change_employee_manager": "Change the specified employee's reporting manager",
}


@dataclass(frozen=True)
class PlannerTrace:
	"""A proposal plus how it was reached, for the prompt-comparison display."""

	proposal: ActionProposal | None
	raw: str | None
	outcome: str
	steps: tuple[ActionProposal, ...] = ()


class WorkflowPlanningAgent:
	"""Propose one allowlisted action; the model never invents a tool or a record reference."""

	def __init__(self) -> None:
		try:
			self._model = ChatModel()
		except ModelUnavailableError:
			self._model = None

	def propose(self, message: str) -> ActionProposal | None:
		return self.plan(message).proposal

	def plan(self, message: str, prompt: str = PLANNER_PROMPT) -> PlannerTrace:
		if self._model is None:
			return PlannerTrace(self._propose_by_rules(message), None, "model unavailable; regex rules used")
		raw = None
		try:
			raw = self._model.invoke(prompt, message[:2000], stage="planning")
			plan = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
			tool, arguments = plan["tool"], plan.get("arguments") or {}
		except Exception:
			return PlannerTrace(self._propose_by_rules(message), raw, "model output unusable; regex rules used")
		if tool is None:
			return PlannerTrace(None, raw, "no transaction proposed")
		proposal, problem = self._validate(tool, arguments, message.casefold())
		if problem == "unknown tool":
			return PlannerTrace(self._propose_by_rules(message), raw, "unknown tool; regex rules used")
		if proposal is None:
			return PlannerTrace(None, raw, f"rejected: {problem}")
		return PlannerTrace(proposal, raw, "proposal accepted", (proposal,))

	def plan_steps(self, message: str, history: list[dict] | None = None) -> PlannerTrace:
		"""Plan up to MAX_PLAN_STEPS transactions, using recent conversation only to resolve references."""
		if self._model is None:
			return self._single(self._propose_by_rules(message), None, "model unavailable; regex rules used")
		context = "\n".join(f"{item['role']}: {item['content']}" for item in history or [])
		raw = None
		try:
			raw = self._model.invoke(
				PLANNER_MULTI_STEP_PROMPT,
				f"Recent conversation:\n{context or '(none)'}\n\nCurrent message: {message[:2000]}",
				stage="planning",
			)
			steps = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["steps"]
			if not isinstance(steps, list):
				raise ValueError("steps must be a list")
		except Exception:
			return self._single(self._propose_by_rules(message), raw, "model output unusable; regex rules used")
		if not steps:
			return PlannerTrace(None, raw, "no transaction proposed")
		if len(steps) > MAX_PLAN_STEPS:
			return PlannerTrace(None, raw, f"rejected: plan exceeds {MAX_PLAN_STEPS} steps")
		# Record references must come from the employee's own words, not from an assistant reply held in memory.
		grounding = "\n".join([item["content"] for item in history or [] if item["role"] == "user"] + [message]).casefold()
		proposals = []
		for step in steps:
			step = step if isinstance(step, dict) else {}
			proposal, problem = self._validate(step.get("tool"), step.get("arguments") or {}, grounding)
			if proposal is None:
				return PlannerTrace(None, raw, f"rejected: {problem}")
			proposals.append(proposal)
		outcome = "proposal accepted" if len(proposals) == 1 else f"plan accepted: {len(proposals)} steps"
		return PlannerTrace(proposals[0], raw, outcome, tuple(proposals))

	@staticmethod
	def _single(proposal: ActionProposal | None, raw: str | None, outcome: str) -> PlannerTrace:
		return PlannerTrace(proposal, raw, outcome, (proposal,) if proposal else ())

	def _validate(self, tool: object, arguments: object, grounding: str) -> tuple[ActionProposal | None, str | None]:
		"""Accept a model-proposed step only if the tool, arguments, and record references all check out."""
		registered = TOOL_REGISTRY.get(tool) if isinstance(tool, str) else None
		if registered is None or not isinstance(arguments, dict):
			return None, "unknown tool"
		try:
			validated = registered[1](**{
				key: value.upper() if key.endswith("_id") else value.casefold()
				for key, value in arguments.items()
			}).model_dump()
		except (AttributeError, TypeError, ValueError):
			return None, "arguments failed the schema"
		if any(key.endswith("_id") and value.casefold() not in grounding for key, value in validated.items()):
			return None, "record ID not in the message"
		return self._build(tool, validated), None

	@staticmethod
	def _build(tool: str, arguments: dict[str, str]) -> ActionProposal:
		confirmation = CONFIRMATIONS[tool].format(operation=arguments.get("operation", "").title())
		return ActionProposal(tool, TOOL_REGISTRY[tool][0], arguments, confirmation)

	@staticmethod
	def _propose_by_rules(message: str) -> ActionProposal | None:
		"""Offline fallback used when the model is unavailable or returns an unusable plan."""
		text = message.casefold()
		if "associate" in text and "lead" in text and "opportunit" in text:
			lead = re.search(r"\bL-\d+\b", message, re.IGNORECASE)
			opportunity = re.search(r"\bO-\d+\b", message, re.IGNORECASE)
			if not lead or not opportunity:
				return None
			return ActionProposal("associate_lead_opportunity", "salesforce", {"lead_id": lead.group().upper(), "opportunity_id": opportunity.group().upper()}, "Associate the specified lead with the opportunity")
		if "convert" in text and "quote" in text:
			quote = re.search(r"\bQ-\d+\b", message, re.IGNORECASE)
			if quote:
				return ActionProposal("convert_quote_to_order", "salesforce", {"quote_id": quote.group().upper()}, "Convert the specified eligible, paid quote to a demo order")
		if "owner" in text and any(word in text for word in ("change", "transfer", "assign")) and "opportunit" in text:
			opportunity = re.search(r"\bO-\d+\b", message, re.IGNORECASE)
			owner = re.search(r"\b\d{4,8}\b", message)
			if opportunity and owner:
				return ActionProposal(
					"create_manager_escalation",
					"support",
					{"opportunity_id": opportunity.group().upper(), "requested_owner_id": owner.group()},
					"Submit a manager review request; this will not change the opportunity owner",
				)
		if any(term in text for term in ("human", "support agent", "service desk", "escalate", "escalation")):
			return ActionProposal("create_support_escalation", "support", {"category": "employee_support"}, "Submit a privacy-minimized request to the local demo support queue")
		period = re.search(r"\bFY\d{2}-P\d{1,2}\b", message, re.IGNORECASE)
		if period and "balance sheet" in text:
			return ActionProposal("erp_generate_balance_sheet", "erp", {"period_id": period.group().upper()}, "Generate a demo balance sheet for the specified closed period")
		if period and any(word in text for word in ("open", "close")) and "period" in text:
			operation = "close" if "close" in text else "open"
			return ActionProposal("erp_reporting_period", "erp", {"operation": operation, "period_id": period.group().upper()}, f"{operation.title()} the specified ERP reporting period")
		if "change" in text and "manager" in text:
			numbers = re.findall(r"\b\d{4}\b", message)
			if len(numbers) >= 2:
				return ActionProposal("hrms_change_employee_manager", "hrms", {"target_employee_id": numbers[0], "new_manager_id": numbers[1]}, "Change the specified employee's reporting manager")
		return None