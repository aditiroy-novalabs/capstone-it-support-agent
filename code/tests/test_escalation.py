"""Tests for escalation triggers and the privacy-minimized handoff summary."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.escalation_summary import escalation_proposal
from agent.triage import TriageResult
from orchestrator.controller import CopilotController
from tools import tool_escalate
from tools.schemas import SupportEscalation

SALES = {"employee_id": "2000", "name": "Taylor Demo", "department": "Sales", "role": "Sales Manager"}


class EscalationTests(unittest.TestCase):
	def setUp(self) -> None:
		self.directory = tempfile.TemporaryDirectory()
		self.tickets = Path(self.directory.name) / "tickets.jsonl"
		self.patch = patch.object(tool_escalate, "ESCALATIONS_FILE", self.tickets)
		self.patch.start()
		self.controller = CopilotController()
		self.controller._triage._model = None
		self.controller._planner._model = None

	def tearDown(self) -> None:
		self.patch.stop()
		self.directory.cleanup()

	def test_summary_keeps_topic_words_but_no_message_text_or_identifiers(self) -> None:
		proposal = escalation_proposal("employee_support", "no_answer", "Why was Jordan Demo's quote Q-300 for 4500 rejected?", ["KB-SALES"])
		SupportEscalation(**proposal.arguments)
		summary = json.dumps(proposal.arguments)
		for private in ("Jordan", "Q-300", "4500"):
			self.assertNotIn(private, summary)
		self.assertIn("rejected", proposal.arguments["topic"])

	def test_security_signal_is_escalated_immediately_with_a_reference(self) -> None:
		response = self.controller.respond("I think my account was hacked", SALES)
		self.assertEqual(response["status"], "security_escalation")
		ticket = json.loads(self.tickets.read_text())
		self.assertEqual(ticket["queue"], "security_review")
		self.assertEqual(ticket["summary"]["reason"], "security_signal")
		self.assertIn(ticket["reference"], response["message"])
		self.assertIsNone(response["proposal"])

	def test_unanswered_question_offers_but_does_not_file(self) -> None:
		result = {"status": "no_evidence", "retrieval": True}
		offered = self.controller._offer_escalation(dict(result), "How do I submit an expense report?", TriageResult("information_request", "knowledge"), "employee_support", type("Context", (), {"department": "Finance"})())
		self.assertEqual(offered["escalation_offer"]["arguments"]["reason"], "no_answer")
		self.assertIn("KB-FINANCE", offered["escalation_offer"]["arguments"]["sources"])
		self.assertFalse(self.tickets.exists())

	def test_no_offer_for_small_talk_or_answered_questions(self) -> None:
		context = type("Context", (), {"department": "Sales"})()
		small_talk = self.controller._offer_escalation({"status": "no_evidence", "retrieval": True}, "thanks", TriageResult("clarification", "knowledge"), "employee_support", context)
		answered = self.controller._offer_escalation({"status": "answered", "retrieval": True}, "How do I reset my password?", TriageResult("information_request", "knowledge"), "employee_support", context)
		self.assertNotIn("escalation_offer", small_talk)
		self.assertNotIn("escalation_offer", answered)

	def test_failed_escalation_does_not_offer_another_escalation(self) -> None:
		proposal = escalation_proposal("employee_support", "user_request")
		with patch("orchestrator.controller.execute_proposal", return_value={"ok": False, "reason": "invalid_escalation_request"}):
			result = self.controller.execute({**proposal.__dict__}, SALES, confirmed=True)
		self.assertFalse(result["ok"])
		self.assertIsNone(result["escalation_offer"])


if __name__ == "__main__":
	unittest.main()
