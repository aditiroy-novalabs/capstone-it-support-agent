"""Streamlit chat for the Phase 1 rule-based baseline; proposals are shown but never executed."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

CODE_ROOT = str(Path(__file__).resolve().parents[1])
if CODE_ROOT in sys.path:
	sys.path.remove(CODE_ROOT)
sys.path.insert(0, CODE_ROOT)

from baseline_agent.baseline_agent import BaselineAgent


def _render(message: dict) -> None:
	with st.chat_message(message["role"]):
		st.markdown(message["content"])
		if proposal := message.get("proposal"):
			arguments = ", ".join(f"{key}={value}" for key, value in proposal["arguments"].items())
			st.warning(f"Proposed action (not executed): {proposal['tool']}({arguments})")
		if rule := message.get("rule"):
			st.caption(f"Rule fired: {rule}")


def main() -> None:
	st.set_page_config(page_title="Baseline Agent (rules only)")
	st.title("Baseline Agent (rules only)")
	st.caption("Phase 1 baseline: keyword and regex rules, with no model, retrieval, memory, sign-in, or role checks.")
	with st.sidebar:
		if st.button("Clear chat"):
			st.session_state["baseline_messages"] = []
	messages = st.session_state.setdefault("baseline_messages", [])
	for message in messages:
		_render(message)
	if prompt := st.chat_input("Ask a How-To question or request a transaction"):
		response = BaselineAgent().respond(prompt)
		messages.append({"role": "user", "content": prompt})
		messages.append({"role": "assistant", "content": response.message, "rule": response.rule, "proposal": response.proposal})
		st.rerun()


if __name__ == "__main__":
	main()
