"""Department-scoped evidence retrieval and grounded answer composition."""

from __future__ import annotations

import os

from knowledge.service import KnowledgeService

from agent.response_composer import NO_ANSWER, ResponseComposer


NO_EVIDENCE_MESSAGE = "I could not find approved information for that question. Try a more specific question or contact your support team."


class KnowledgeSupportAgent:
	def __init__(self) -> None:
		self._knowledge = KnowledgeService()
		self._composer = ResponseComposer()

	def answer(self, question: str, department: str, role: str | None = None, history: list[dict] | None = None, use_retrieval: bool = True, max_words: int | None = None) -> dict:
		if not use_retrieval:
			return {"message": self._composer.compose_ungrounded(question), "citations": []}
		history = history or []
		contextual_query = " ".join(
			item.get("content", "") for item in history[-6:] if item.get("role") == "user"
		)
		matches = self._knowledge.search(question, department, role=role)
		answer_history = None
		if not matches and contextual_query:
			# A follow-up only makes sense with the conversation. Rewrite it as a standalone question and use that
			# same question for retrieval and drafting, so the drafter judges the evidence against what was meant.
			# COPILOT_FOLLOWUP_REWRITE=off restores the pre-fix behaviour, for before/after demonstrations only.
			if os.environ.get("COPILOT_FOLLOWUP_REWRITE", "on") != "off":
				question = self._composer.standalone_question(question, history) or question
			matches = self._knowledge.search(f"{contextual_query} {question}", department, role=role)
			answer_history = history
		if not matches:
			return {"message": NO_EVIDENCE_MESSAGE, "citations": []}
		answer = self._composer.compose_grounded(question, matches, answer_history, max_words)
		if answer.strip(" .`\"'") == NO_ANSWER:
			return {"message": NO_EVIDENCE_MESSAGE, "citations": []}
		citations = list({item["citation"]["source_id"]: item["citation"] for item in matches}.values())
		return {"message": answer, "citations": citations}
