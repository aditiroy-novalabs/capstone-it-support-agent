"""Tests for feedback storage, reviewed policy proposals, and policy-driven behaviour changes."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from policy_rlhf.feedback_collector import load_feedback, submit_feedback, topic_terms
from policy_rlhf.policy_checker import answer_style, authorize_action, declined_topic, load_policy
from policy_rlhf.policy_updater import approve, propose_from_feedback, reject, rollback


class FeedbackAdaptationTests(unittest.TestCase):
	def setUp(self) -> None:
		self.directory = Path(tempfile.mkdtemp())
		self.feedback = self.directory / "feedback.jsonl"
		self.queue = self.directory / "queue.jsonl"
		self.history = self.directory / "history"
		self.policy = self.directory / "policy.json"
		# A fixed starting policy, so the tests do not depend on changes published to the live policy file.
		self.policy.write_text(json.dumps({"schema_version": 1, "policy_version": "1.0.0", "approved": True, "change": {}, "rules": []}))

	def tearDown(self) -> None:
		shutil.rmtree(self.directory)

	def rate(self, rating: int, reason: str, question: str, route: str = "knowledge") -> None:
		submit_feedback(rating, reason, {"route": route, "sources": ["KB-SALES"], "question": question}, path=self.feedback)

	def propose(self) -> list[dict]:
		return propose_from_feedback(2, self.feedback, self.policy, self.queue)

	def test_feedback_keeps_topic_words_but_not_text_or_identifiers(self) -> None:
		self.rate(1, "incorrect", "What commission does Jordan Demo get on quote Q-300 for employee 3001?")
		record = load_feedback(self.feedback)[0]
		self.assertIn("commission", record["topic_terms"])
		self.assertNotIn("question", record)
		self.assertNotIn("jordan", " ".join(record["topic_terms"]))
		self.assertFalse(any(character.isdigit() for term in record["topic_terms"] for character in term))
		self.assertEqual(topic_terms("my password"), ["password"])

	def test_one_report_is_not_enough_to_propose_a_change(self) -> None:
		self.rate(1, "incorrect", "What is the commission rate for sales reps?")
		self.assertEqual(self.propose(), [])

	def test_repeated_incorrect_reports_propose_a_decline_rule_excluding_liked_terms(self) -> None:
		self.rate(1, "incorrect", "What is the commission rate for sales reps?")
		self.rate(2, "incorrect", "How much commission do sales reps earn?")
		self.rate(5, "helpful", "What is the discount approval limit for sales quotes?")
		proposals = self.propose()
		self.assertEqual(len(proposals), 1)
		rule = proposals[0]["rule"]
		self.assertEqual(rule["type"], "decline_topic")
		self.assertIn("commission", rule["terms"])
		self.assertNotIn("sales", rule["terms"])
		self.assertEqual(self.propose(), [], "a pending proposal is not staged twice")

	def test_feedback_never_changes_policy_until_an_admin_approves(self) -> None:
		for _ in range(2):
			self.rate(1, "too_long", "How do I convert a quote to an order?")
		proposal = self.propose()[0]
		self.assertIsNone(answer_style(load_policy(self.policy)))
		with self.assertRaises(PermissionError):
			approve(proposal["proposal_id"], "employee", policy_path=self.policy, queue_path=self.queue, history_dir=self.history)
		version = approve(proposal["proposal_id"], "policy_admin", policy_path=self.policy, queue_path=self.queue, history_dir=self.history)
		self.assertEqual(version, "1.1.0")
		self.assertEqual(answer_style(load_policy(self.policy))["max_words"], 80)
		self.assertEqual(rollback("policy_admin", self.policy, self.history), "1.0.0")
		self.assertIsNone(answer_style(load_policy(self.policy)))

	def test_rejected_proposal_cannot_be_approved(self) -> None:
		for _ in range(2):
			self.rate(1, "too_long", "How do I reset my password?")
		proposal_id = self.propose()[0]["proposal_id"]
		reject(proposal_id, "policy_admin", self.queue)
		with self.assertRaises(ValueError):
			approve(proposal_id, "policy_admin", policy_path=self.policy, queue_path=self.queue, history_dir=self.history)

	def test_decline_rule_matches_whole_words_and_does_not_affect_actions(self) -> None:
		document = json.loads(self.policy.read_text())
		document["rules"].append({"id": "decline-commission", "type": "decline_topic", "terms": ["commission"], "message": "Not covered by the approved knowledge base."})
		self.policy.write_text(json.dumps(document))
		policy = load_policy(self.policy)
		self.assertIsNotNone(declined_topic(policy, "What is the Commission rate?"))
		self.assertIsNone(declined_topic(policy, "What is the discount approval limit?"))
		self.assertIsNone(declined_topic(policy, "Explain decommissioning"))
		user = {"department": "Sales", "role": "Sales Manager"}
		self.assertEqual(authorize_action("salesforce", "convert_quote_to_order", user, True, self.policy), (True, "allowed"))

	def test_invalid_feedback_rules_fail_validation(self) -> None:
		document = json.loads(self.policy.read_text())
		for bad in (
			{"id": "x", "type": "answer_style", "max_words": 5},
			{"id": "x", "type": "decline_topic", "terms": ["<script>"], "message": "Not covered here at all."},
			{"id": "x", "type": "grant_access", "role": "CXO"},
		):
			document["rules"] = [bad]
			self.policy.write_text(json.dumps(document))
			with self.assertRaises(ValueError):
				load_policy(self.policy)


if __name__ == "__main__":
	unittest.main()
