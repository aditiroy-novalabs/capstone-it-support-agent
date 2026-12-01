"""Compose validated settings, authenticated context, and request controller."""

from __future__ import annotations

from config.settings import Settings
from orchestrator.controller import CopilotController
from policy_rlhf.policy_checker import load_policy
from safety.guardrails import contains_credential
from safety.output_validation import validate_message


class ApplicationService:
	def __init__(self) -> None:
		self.settings = Settings.from_environment()
		self.policy = load_policy(self.settings.policy_path)
		self.controller = CopilotController()

	def respond(self, message: str, user: dict, history: list[dict] | None = None, planner_variant: str | None = None, use_retrieval: bool = True) -> dict:
		if contains_credential(message):
			return {"message": "Do not enter passwords, MFA codes, recovery codes, or tokens in chat. Use the approved sign-in or recovery process.", "citations": [], "proposal": None}
		response = self.controller.respond(message, user, history, planner_variant, use_retrieval)
		text, citations, _ = validate_message(response["message"], response.get("citations", []))
		return {**response, "message": text, "citations": citations}

	def execute(self, proposal: dict, user: dict, confirmed: bool) -> dict:
		return self.controller.execute(proposal, user, confirmed=confirmed)
