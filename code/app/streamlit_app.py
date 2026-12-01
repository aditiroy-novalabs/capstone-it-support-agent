"""Streamlit UI entrypoint for the fixture-backed demo sign-in."""

from __future__ import annotations

import streamlit as st
import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

try:
	from .authentication import AuthenticatedUser, authenticate
except ImportError:
	from authentication import AuthenticatedUser, authenticate

from agent.prompts import DEFAULT_PLANNER_VARIANT, PLANNER_PROMPT_VARIANTS
from app.application import ApplicationService
from policy_rlhf.feedback_collector import submit_feedback
from safety.guardrails import contains_credential
from safety.pii_filter import mask_pii
from safety.output_validation import validate_message
from monitoring.logging_config import log_event
from session.planning import cancel_remaining, current_step, new_plan, record_result


@st.cache_resource
def _application() -> ApplicationService:
	return ApplicationService()


def _submit_login() -> None:
	user = authenticate(
		st.session_state.get("login_employee_id", ""),
		st.session_state.get("login_password", ""),
	)
	st.session_state["authenticated_user"] = user.to_session() if user else None
	st.session_state["auth_error"] = None if user else "Invalid User"
	st.session_state["login_employee_id"] = ""
	st.session_state["login_password"] = ""


def _logout() -> None:
	for key in list(st.session_state.keys()):
		st.session_state.pop(key)


def _render_citations(citations: list[dict]) -> None:
	for citation in citations:
		st.caption(f"Source: {mask_pii(citation['title'])} ({citation['version']}, {mask_pii(citation['source_id'])})")


def _reset_conversation() -> None:
	"""Clear short-term memory and any pending plan; the signed-in identity is kept."""
	st.session_state["messages"] = []
	st.session_state["pending_plan"] = None


def _plan_status(plan: dict) -> str:
	icons = {"pending": "⏳", "completed": "✅", "failed": "❌", "not run": "⏭️", "cancelled": "🚫"}
	return "\n".join(
		f"{number}. {icons[step['status']]} {step['proposal']['confirmation']} ({step['status']})"
		for number, step in enumerate(plan["steps"], start=1)
	)


def _escalate(user: dict, index: int) -> None:
	"""The employee's click on an escalation offer is their confirmation; the ticket is filed once."""
	message = st.session_state["messages"][index]
	offer = message.pop("escalation_offer", None)
	if not offer:
		return
	result = _application().execute(offer, user, confirmed=True)
	cleaned_message, _, _ = validate_message(result["message"], [])
	st.session_state["messages"].append({"role": "assistant", "content": mask_pii(cleaned_message), "citations": []})


def _confirm_action(user: dict) -> None:
	plan = st.session_state["pending_plan"]
	index = current_step(plan)
	result = _application().execute(plan["steps"][index]["proposal"], user, confirmed=True)
	record_result(plan, result["ok"])
	cleaned_message, citations, _ = validate_message(result["message"], [])
	cleaned_message = mask_pii(cleaned_message)
	if len(plan["steps"]) > 1:
		cleaned_message = f"Step {index + 1} of {len(plan['steps'])}: {cleaned_message}"
		if current_step(plan) is None:
			heading = "Plan finished" if result["ok"] else "Plan stopped"
			cleaned_message += f"\n\n{heading}:\n{_plan_status(plan)}"
	st.session_state["messages"].append({"role": "assistant", "content": cleaned_message, "citations": citations, "escalation_offer": result.get("escalation_offer")})
	if current_step(plan) is None:
		st.session_state["pending_plan"] = None


def main() -> None:
	st.set_page_config(page_title="Enterprise IT Support Copilot")
	st.title("Enterprise IT Support Copilot")

	if st.session_state.get("authenticated_user"):
		user = st.session_state["authenticated_user"]
		profile = AuthenticatedUser.from_session(user)
		with st.sidebar:
			st.write(f"**{profile.name}**")
			st.caption(f"{profile.role} | {profile.department}")
			st.caption(f"Employee number: {profile.employee_id}")
			st.button("Log out", on_click=_logout)
			variants = list(PLANNER_PROMPT_VARIANTS)
			planner_variant = st.selectbox(
				"Planner prompt (demo)", variants, index=variants.index(DEFAULT_PLANNER_VARIANT), key="planner_variant",
				help="Prompt-comparison demo: choose which planner prompt handles the next message.",
			)
			use_memory = st.toggle(
				"Use conversation memory (demo)", value=True, key="use_memory",
				help="Memory-comparison demo: turn off to handle each message without the earlier conversation.",
			)
			st.button("Reset conversation", on_click=_reset_conversation, help="Clears the conversation memory and any pending plan.")
			use_retrieval = st.toggle(
				"Use knowledge retrieval (demo)", value=True, key="use_retrieval",
				help="Retrieval-comparison demo: turn off to have the model answer without the knowledge base.",
			)
		st.subheader("Chat")
		if "messages" not in st.session_state:
			st.session_state["messages"] = []
		if "pending_plan" not in st.session_state:
			st.session_state["pending_plan"] = None
		for index, message in enumerate(st.session_state["messages"]):
			with st.chat_message(message["role"]):
				st.markdown(message["content"])
				_render_citations(message.get("citations", []))
				if triage := message.get("triage"):
					st.caption(f"Triage: {triage['intent']} (route: {triage['route']})")
				if message.get("escalation_offer"):
					label = "Escalate to the IT service desk" if message["escalation_offer"]["arguments"]["category"] == "technical_support" else "Escalate to the service desk"
					st.button(label, key=f"escalate_{index}", on_click=_escalate, args=(user, index), help="Files a support ticket with a short summary; your message text is not included.")
				if message.get("retrieval") is not None:
					st.caption("Retrieval: on" if message["retrieval"] else "Retrieval: off (answered by the model alone, without the knowledge base)")
				if memory := message.get("memory"):
					st.caption(f"Memory: {memory['messages']} earlier messages used as context" if memory["messages"] else "Memory: no earlier messages used")
				if (policy := message.get("policy")) and policy.get("rules"):
					st.caption(f"Policy v{policy['version']} applied: {', '.join(policy['rules'])}")
				if planner := message.get("planner"):
					st.caption(f"Planner prompt: {planner['variant']} | Outcome: {planner['outcome']}")
					if planner.get("raw"):
						st.code(mask_pii(planner["raw"][:500]), language="json")
		plan = st.session_state.get("pending_plan")
		if plan:
			index = current_step(plan)
			proposal = plan["steps"][index]["proposal"]
			arguments = {key: value for key, value in proposal["arguments"].items() if value}
			if proposal["tool"] == "hrms_change_employee_manager":
				arguments = {key: f"****{value[-2:]}" for key, value in arguments.items()}
			if len(plan["steps"]) > 1:
				st.info(f"Plan ({len(plan['steps'])} steps):\n{_plan_status(plan)}")
				label = f"Confirm step {index + 1} of {len(plan['steps'])}"
			else:
				label = "Confirm demo action"
			st.warning(f"{label}: {proposal['confirmation']}\n\nTarget: {', '.join(arguments.values())}")
			confirm_col, cancel_col = st.columns(2)
			with confirm_col:
				st.button("Confirm and execute", type="primary", on_click=_confirm_action, args=(user,))
			with cancel_col:
				if st.button("Cancel action"):
					completed = sum(step["status"] == "completed" for step in plan["steps"])
					cancel_remaining(plan)
					st.session_state["pending_plan"] = None
					text = "Action cancelled. No system changes were made." if not completed else f"Remaining steps cancelled. {completed} completed step(s) are unchanged.\n\n{_plan_status(plan)}"
					st.session_state["messages"].append({"role": "assistant", "content": text, "citations": []})
					st.rerun()
		if prompt := st.chat_input("Ask a How-To, information question, or supported transaction"):
			if contains_credential(prompt):
				log_event("safety_blocked", "ui", "blocked", "credential_in_chat")
				response = {"message": "Do not enter passwords, MFA codes, recovery codes, or tokens in chat. Use the approved sign-in or recovery process.", "citations": [], "proposal": None}
			else:
				st.session_state["messages"].append({"role": "user", "content": mask_pii(prompt), "citations": []})
				try:
					history = st.session_state["messages"][:-1] if use_memory else []
					response = _application().respond(prompt, user, history, planner_variant, use_retrieval)
				except Exception:
					log_event("dependency_failed", "ui", "failed", "unexpected_error", stage="request")
					response = {"message": "The request could not be completed safely. Please retry or contact your support team.", "citations": [], "proposal": None}
			blocked = contains_credential(prompt)
			if blocked:
				route = None  # never keep or rate a message that contained a credential
			elif response.get("proposal"):
				route = "transaction"
			elif (response.get("policy") or {}).get("declined"):
				route = "declined"
			else:
				route = "knowledge" if response.get("retrieval") is not None else "other"
			st.session_state["messages"].append({
				"role": "assistant", "content": response["message"], "citations": response["citations"],
				"triage": response.get("triage"), "planner": response.get("planner"), "retrieval": response.get("retrieval"),
				"memory": response.get("memory"), "policy": response.get("policy"), "route": route, "escalation_offer": response.get("escalation_offer"), "question": "" if blocked else mask_pii(prompt),
			})
			if response.get("proposal"):
				st.session_state["pending_plan"] = new_plan(response.get("plan") or [response["proposal"]])
			st.rerun()
		rated = next((message for message in reversed(st.session_state["messages"]) if message.get("route")), None)
		if rated:
			with st.expander("Rate the last answer"):
				st.caption(f"Rating the answer to: {rated['question'][:120]}")
				with st.form("feedback_form", clear_on_submit=True):
					rating = st.slider("Helpfulness", min_value=1, max_value=5, value=4)
					reason = st.selectbox("Reason", ["helpful", "incorrect", "too_long", "unsafe", "stale", "privacy", "other"])
					if st.form_submit_button("Submit feedback"):
						submit_feedback(rating, reason, {
							"route": rated["route"], "sources": [item.get("source_id") for item in rated.get("citations", [])],
							"question": rated["question"], "policy_version": (rated.get("policy") or {}).get("version", ""),
						})
						st.success("Feedback recorded for review. It does not change the copilot until a policy administrator approves a change.")
		return

	st.header("Sign in")
	with st.form("login_form"):
		st.text_input("Employee ID", type="password", key="login_employee_id")
		st.text_input("Password", type="password", key="login_password")
		st.form_submit_button("Sign in", on_click=_submit_login)

	if error := st.session_state.get("auth_error"):
		st.error(error)


if __name__ == "__main__":
	main()
