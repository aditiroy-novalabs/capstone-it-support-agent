"""Phase 1 baseline: keyword and regex rules only; no model, retrieval, memory, or authorization."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from agent.planner import WorkflowPlanningAgent


FALLBACK = "Sorry, I don't understand that request. Please rephrase it."
# Each rule fires when every keyword is present; the first matching rule wins.
HOWTO_RULES = (
	("password-reset", ("password",), "Use your organization's identity self-service portal to reset your password. Never share your password or MFA code with anyone."),
	("mfa-help", ("mfa",), "Re-register your MFA device through the identity self-service portal. Report unexpected MFA prompts to the security team."),
	("vpn-help", ("vpn",), "Reconnect the VPN client and sign in again. If it still fails, contact the service desk."),
	("lead-association", ("associate", "lead"), "A lead can be associated with an opportunity when both belong to the same account and owner. Provide the lead ID and opportunity ID to request it."),
	("quote-conversion", ("convert", "quote"), "A quote can be converted to an order once it is approved and paid. Provide the quote ID to request it."),
	("reporting-period", ("reporting period",), "A reporting period is opened after the prior period is closed, and closed once reconciliations and approval are complete. Provide the period ID to request it."),
	("balance-sheet", ("balance sheet",), "A balance sheet can be generated for a closed reporting period. Provide the period ID to request it."),
	("manager-change", ("change", "manager"), "A reporting-manager change needs the employee ID and the new manager ID. Provide both to request it."),
)


@dataclass(frozen=True)
class BaselineResponse:
	rule: str
	message: str
	proposal: dict | None


class BaselineAgent:
	"""Answer from fixed rules; each message is handled on its own."""

	def respond(self, message: str) -> BaselineResponse:
		proposal = WorkflowPlanningAgent._propose_by_rules(message)
		if proposal is not None:
			return BaselineResponse(f"transaction:{proposal.tool}", f"Ready to run: {proposal.confirmation}.", asdict(proposal))
		text = message.casefold()
		for rule, keywords, answer in HOWTO_RULES:
			if all(keyword in text for keyword in keywords):
				return BaselineResponse(f"howto:{rule}", answer, None)
		return BaselineResponse("fallback", FALLBACK, None)
