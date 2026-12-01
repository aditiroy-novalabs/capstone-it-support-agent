"""Tests for scoped chat retrieval and fixture-backed workflows."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.planner import ActionProposal, WorkflowPlanningAgent
from agent.triage import TriageAgent
from orchestrator.controller import CopilotController
from knowledge.service import KnowledgeService
from tool_retrieval.retriever import AuthorizedRetriever
from tool_retrieval.faiss_store import FaissStore
from policy_rlhf.policy_checker import authorize_action
from safety.guardrails import contains_credential
from safety.output_validation import validate_message
from monitoring.event_builder import build_event, validate_event
from tools.gateway import authorize_proposal, requested_workflow_denial
from tools.mcp_gateway import call_tool
from tools.schemas import AssociateLeadOpportunity


class ChatWorkflowTests(unittest.TestCase):
	def test_knowledge_search_filters_by_department(self) -> None:
		service = KnowledgeService()
		sales_results = service.search("associate lead opportunity", "Sales")
		finance_results = service.search("associate lead opportunity", "Finance")
		it_results = service.search("forgot my password MFA", "Finance", role="Finance Analyst")
		hr_results = service.search("forgot my password MFA", "HR", role="HR Specialist")
		sales_it_results = service.search("forgot my password MFA", "Sales", role="Sales Representative")
		cxo_results = service.search("forgot my password MFA", "CXO", role="CEO")
		sales_hr_results = service.search("change an employee manager", "Sales", role="Sales Manager")

		self.assertTrue(any(item["citation"]["source_id"] == "KB-SALES" for item in sales_results))
		self.assertFalse(any(item["citation"]["source_id"].startswith("KB-SALES") for item in finance_results))
		self.assertTrue(any(item["citation"]["source_id"] == "KB-IT" for item in it_results))
		self.assertTrue(any(item["citation"]["source_id"] == "KB-IT" for item in hr_results))
		self.assertTrue(any(item["citation"]["source_id"] == "KB-IT" for item in sales_it_results))
		self.assertTrue(any(item["citation"]["source_id"] == "KB-IT" for item in cxo_results))
		self.assertFalse(any(item["citation"]["source_id"] == "KB-HR" for item in sales_hr_results))
		self.assertTrue(all(item["citation"]["source_id"] == "KB-IT" for item in it_results))

	def test_it_request_filters_out_higher_ranked_domain_chunks(self) -> None:
		retriever = AuthorizedRetriever(Path("unused"))
		documents = [
			{"source_id": "KB-FINANCE", "title": "Finance KB", "version": "2.0", "department": "Finance", "approved": True, "text": "Finance reporting content."},
			{"source_id": "KB-IT", "title": "IT KB", "version": "1.0", "department": "IT", "audience": ["Finance"], "approved": True, "text": "Password reset guidance."},
		]
		ranked_chunks = [
			{"source_id": "KB-FINANCE", "department": "Finance", "text": "irrelevant Finance match"},
			{"source_id": "KB-IT", "department": "IT", "text": "reset password in self-service"},
		]
		with patch.object(retriever._store, "search_persisted", return_value=ranked_chunks) as search:
			results = retriever.search("how to reset my password", "Finance", documents, role="Finance Analyst")

		self.assertEqual(search.call_args.args[3], 2)
		self.assertTrue(results)
		self.assertTrue(all(item["department"] == "IT" for item in results))

	def test_employee_transfer_retrieval_is_limited_to_hr_book(self) -> None:
		retriever = AuthorizedRetriever(Path("unused"))
		documents = [
			{"source_id": "KB-FINANCE", "title": "Finance KB", "version": "2.0", "department": "Finance", "approved": True, "text": "Finance access review when teams change."},
			{"source_id": "KB-HR", "title": "HR KB", "version": "2.0", "department": "HR", "audience": ["HR", "CXO"], "approved": True, "text": "Transfer an employee using Change Job in Workday."},
			{"source_id": "KB-IT", "title": "IT KB", "version": "1.0", "department": "IT", "audience": ["Finance", "HR", "Sales", "CXO"], "approved": True, "text": "Review access when teams change."},
		]
		ranked_chunks = [{"source_id": "KB-HR", "department": "HR", "text": "Transfer using Workday."}]
		with patch.object(retriever._store, "search_persisted", return_value=ranked_chunks) as search:
			results = retriever.search("How to transfer an employee to another team or department", "HR", documents, role="HR Manager")

		self.assertTrue(all(item["department"] == "HR" for item in search.call_args.args[2]))
		self.assertEqual(results, ranked_chunks)

	def test_finance_user_gets_hr_scope_explanation_for_transfer_query(self) -> None:
		controller = CopilotController()
		controller._triage._model = None
		controller._planner._model = None
		user = {"employee_id": "3000", "name": "Casey Example", "department": "Finance", "role": "Finance Manager"}
		answer = controller.respond("How to Transfer an employee to another team or department", user)

		self.assertIn("Finance Manager", answer["message"])
		self.assertIn("not in the knowledge scope", answer["message"])
		self.assertIn("contact HR", answer["message"])
		self.assertEqual(answer["citations"], [])

	def test_offline_lexical_ranking_prefers_relevant_authorized_source(self) -> None:
		documents = [
			{"source_id": "KB-FINANCE", "text": "Finance reporting periods and balance sheets require a close checklist."},
			{"source_id": "KB-IT", "text": "To reset a forgotten password, open the Self-Service Password Portal and verify your identity."},
		]
		results = FaissStore._search_lexically("how can I reset my password", documents, 1)
		self.assertEqual(results[0]["source_id"], "KB-IT")

	def test_knowledge_answer_deduplicates_source_citations(self) -> None:
		from agent.knowledge_support import KnowledgeSupportAgent

		agent = KnowledgeSupportAgent()
		citation = {"source_id": "KB-IT", "title": "IT KB", "version": "1.0"}
		matches = [{"text": "first chunk", "citation": citation}, {"text": "second chunk", "citation": citation}]
		with patch.object(agent._knowledge, "search", return_value=matches), patch.object(agent._composer, "compose_grounded", return_value="Use the self-service portal."):
			answer = agent.answer("How can I reset my password?", "Finance", "Finance Analyst")

		self.assertEqual(answer["citations"], [citation])

	def test_knowledge_answer_does_not_mix_unrelated_history_into_current_query(self) -> None:
		from agent.knowledge_support import KnowledgeSupportAgent

		agent = KnowledgeSupportAgent()
		citation = {"source_id": "KB-FINANCE", "title": "Finance KB", "version": "2.0"}
		matches = [{"text": "Close the period after reconciliations and approval.", "citation": citation}]
		history = [{"role": "user", "content": "How can I reset my password?"}]
		with patch.object(agent._knowledge, "search", return_value=matches) as search, patch.object(agent._composer, "compose_grounded", return_value="Close after checks.") as compose:
			agent.answer("How to close ERP reporting period", "Finance", "Finance Manager", history)

		search.assert_called_once_with("How to close ERP reporting period", "Finance", role="Finance Manager")
		self.assertIsNone(compose.call_args.args[2])

	def test_cxo_password_answer_ignores_prior_quote_conversion_turn(self) -> None:
		from agent.knowledge_support import KnowledgeSupportAgent

		agent = KnowledgeSupportAgent()
		it_citation = {"source_id": "KB-IT", "title": "IT Knowledge Base", "version": "1.0"}
		it_matches = [{"text": "KB-IT-010 Reset a forgotten password using the Self-Service Password Portal.", "citation": it_citation}]
		history = [
			{"role": "user", "content": "How do I convert quote Q-300 to an order?"},
			{"role": "assistant", "content": "The quote must be approved and paid."},
		]
		with patch.object(agent._knowledge, "search", return_value=it_matches), patch.object(agent._composer, "compose_grounded", return_value="Use the Self-Service Password Portal.") as compose:
			answer = agent.answer("How to reset my password", "CXO", "CEO", history)

		self.assertEqual(answer["citations"], [it_citation])
		self.assertEqual(answer["message"], "Use the Self-Service Password Portal.")
		self.assertIsNone(compose.call_args.args[2])

	def test_how_can_question_routes_to_knowledge(self) -> None:
		triage = TriageAgent()
		triage._model = None
		result = triage.classify("how can i close a fiscal period?")
		self.assertEqual(result.route, "knowledge")

	def test_planner_only_proposes_supported_actions_with_explicit_ids(self) -> None:
		proposal = WorkflowPlanningAgent._propose_by_rules("Associate lead L-100 with opportunity O-200")
		self.assertIsNotNone(proposal)
		self.assertEqual(proposal.arguments, {"lead_id": "L-100", "opportunity_id": "O-200"})
		self.assertIsNone(WorkflowPlanningAgent._propose_by_rules("Associate a lead with an opportunity"))

	def test_application_gate_uses_trusted_department_and_role(self) -> None:
		period = WorkflowPlanningAgent._propose_by_rules("Open ERP reporting period FY26-P12")
		self.assertIsNotNone(period)
		self.assertIsNone(authorize_proposal(period, {"department": "Finance", "role": "Finance Manager"}))
		self.assertIsNotNone(authorize_proposal(period, {"department": "Finance", "role": "Finance Analyst"}))
		hr_change = WorkflowPlanningAgent._propose_by_rules("Change employee 4001 manager to 1001")
		self.assertIsNotNone(hr_change)
		self.assertIsNone(authorize_proposal(hr_change, {"department": "HR", "role": "HR Specialist"}))
		self.assertIsNotNone(authorize_proposal(hr_change, {"department": "HR", "role": "HR Business Partner"}))
		sales_change = WorkflowPlanningAgent._propose_by_rules("Associate lead L-100 with opportunity O-200")
		self.assertIsNotNone(sales_change)
		self.assertIsNone(authorize_proposal(sales_change, {"department": "Sales", "role": "Sales Representative"}))
		self.assertIsNotNone(authorize_proposal(sales_change, {"department": "Sales", "role": "Sales Operations"}))
		allowed, reason = authorize_action("erp", "erp_generate_balance_sheet", {"department": "Finance", "role": "Finance Analyst"}, confirmed=True)
		self.assertTrue(allowed, reason)

	def test_unauthorized_role_gets_specific_transaction_guidance(self) -> None:
		user = {"department": "Finance", "role": "Finance Manager"}
		message = requested_workflow_denial("How do I associate a lead with an opportunity?", user)
		self.assertIsNotNone(message)
		self.assertIn("Finance Manager", message)
		self.assertIn("Salesforce", message)
		self.assertIn("Sales Representative", message)
		self.assertIn("general guidance", message)

		allowed = requested_workflow_denial("How do I close an ERP reporting period?", user)
		self.assertIsNone(allowed)

	def test_controller_explains_unauthorized_incomplete_transaction(self) -> None:
		controller = CopilotController()
		controller._triage._model = None
		controller._planner._model = None
		user = {"employee_id": "3000", "name": "Casey Example", "department": "Finance", "role": "Finance Manager"}
		answer = controller.respond("How do I associate a lead with an opportunity?", user)
		self.assertIn("for the Finance Manager role", answer["message"])
		self.assertIn("Salesforce", answer["message"])

	def test_policy_requires_confirmation_and_fails_closed(self) -> None:
		user = {"department": "Sales", "role": "Sales Manager"}
		allowed, reason = authorize_action("salesforce", "associate_lead_opportunity", user, confirmed=False)
		self.assertFalse(allowed)
		self.assertEqual(reason, "confirmation_required")
		allowed, reason = authorize_action("salesforce", "associate_lead_opportunity", {"department": "Sales"}, confirmed=True)
		self.assertFalse(allowed)
		self.assertEqual(reason, "role_scope_denied")
		with tempfile.TemporaryDirectory() as temporary_directory:
			policy_path = Path(temporary_directory) / "invalid-policy.json"
			policy_path.write_text("{}", encoding="utf-8")
			allowed, reason = authorize_action("salesforce", "associate_lead_opportunity", user, confirmed=True, path=policy_path)
			self.assertFalse(allowed)
			self.assertEqual(reason, "policy_unavailable")

	def test_tool_schema_rejects_extra_or_malformed_fields(self) -> None:
		with self.assertRaises(ValueError):
			AssociateLeadOpportunity(lead_id="L-100", opportunity_id="O-200", department="Sales")
		with self.assertRaises(ValueError):
			AssociateLeadOpportunity(lead_id="unknown", opportunity_id="O-200")

	def test_output_validation_masks_directory_pii_and_event_schema_is_allowlisted(self) -> None:
		message, citations, valid = validate_message(
			"Contact Alex Sample at alex@example.com about employee 3000.",
			[{"source_id": "KB-1", "title": "Alex Sample procedure", "version": "1"}],
		)
		self.assertTrue(valid)
		self.assertNotIn("Alex Sample", message)
		self.assertNotIn("alex@example.com", message)
		self.assertNotIn("3000", message)
		self.assertFalse(contains_credential("If you think your password is known to someone else, change it immediately."))
		self.assertNotIn("Alex Sample", citations[0]["title"])
		event = build_event("response_delivered", "controller", "success")
		self.assertTrue(validate_event(event))
		event["message"] = "raw user prompt"
		self.assertFalse(validate_event(event))

	def test_owner_change_is_escalated_not_executed_as_a_salesforce_write(self) -> None:
		proposal = WorkflowPlanningAgent._propose_by_rules("Change opportunity O-200 owner to employee 2001")
		self.assertEqual(proposal.tool, "create_manager_escalation")
		self.assertIsNone(authorize_proposal(proposal, {"department": "Sales", "role": "Sales Manager"}))
		self.assertIsNotNone(authorize_proposal(proposal, {"department": "Finance", "role": "Finance Manager"}))

	def test_controller_returns_cited_department_scoped_answers_and_blocks_secrets(self) -> None:
		controller = CopilotController()
		user = {"employee_id": "2000", "name": "Taylor Demo", "department": "Sales", "role": "Sales Manager"}
		answer = controller.respond("How do I associate a lead with an opportunity?", user)
		blocked = controller.respond("My password is secret123", user)

		self.assertTrue(any(item["source_id"] == "KB-SALES" for item in answer["citations"]))
		self.assertTrue(contains_credential("My password is secret123"))
		self.assertIn("Do not enter passwords", blocked["message"])

	def test_controller_retrieves_relevant_article_for_each_knowledge_domain(self) -> None:
		cases = [
			({"employee_id": "2000", "name": "Sales Sample", "department": "Sales", "role": "Sales Manager"}, "How do I associate a lead with an opportunity?", "KB-SALES", "KB-SALES-010"),
			({"employee_id": "3000", "name": "Finance Sample", "department": "Finance", "role": "Finance Manager"}, "How do I close an ERP reporting period?", "KB-FINANCE", "KB-FIN-011"),
			({"employee_id": "4000", "name": "HR Sample", "department": "HR", "role": "HR Manager"}, "How to transfer an employee to another team or department", "KB-HR", "KB-HR-031"),
			({"employee_id": "3000", "name": "Finance Sample", "department": "Finance", "role": "Finance Manager"}, "How can I reset my password?", "KB-IT", "KB-IT-010"),
		]
		with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
			controller = CopilotController()
			controller._triage._model = None
			controller._planner._model = None
			for user, question, expected_source, expected_article in cases:
				with self.subTest(source=expected_source):
					response = controller.respond(question, user)
					self.assertFalse(response.get("proposal"))
					self.assertEqual([item["source_id"] for item in response["citations"]], [expected_source])
					self.assertIn(expected_article, response["message"])

	def test_mcp_server_rechecks_scope_and_association_rules(self) -> None:
		with tempfile.TemporaryDirectory() as fixture_dir:
			previous = os.environ.get("COPILOT_FIXTURE_DIR")
			os.environ["COPILOT_FIXTURE_DIR"] = fixture_dir
			try:
				denied = call_tool("salesforce", "associate_lead_opportunity", {
					"employee_id": "3000", "lead_id": "L-100", "opportunity_id": "O-200",
				})
				mismatch = call_tool("salesforce", "associate_lead_opportunity", {
					"employee_id": "2000", "lead_id": "L-100", "opportunity_id": "O-201",
				})
				unpaid = call_tool("salesforce", "convert_quote_to_order", {
					"employee_id": "2000", "quote_id": "Q-301",
				})
				success = call_tool("salesforce", "associate_lead_opportunity", {
					"employee_id": "2000", "lead_id": "L-100", "opportunity_id": "O-200",
				})
				period = call_tool("erp", "erp_reporting_period", {
					"employee_id": "3000", "operation": "open", "period_id": "FY26-P12",
				})
				period_retry = call_tool("erp", "erp_reporting_period", {
					"employee_id": "3000", "operation": "open", "period_id": "FY26-P12",
				})
				analyst_denial = call_tool("erp", "erp_reporting_period", {
					"employee_id": "3001", "operation": "close", "period_id": "FY26-P11",
				})
				manager_change = call_tool("hrms", "hrms_change_employee_manager", {
					"employee_id": "4000", "target_employee_id": "4001", "new_manager_id": "1001",
				})
				manager_retry = call_tool("hrms", "hrms_change_employee_manager", {
					"employee_id": "4000", "target_employee_id": "4001", "new_manager_id": "1001",
				})
			finally:
				if previous is None:
					os.environ.pop("COPILOT_FIXTURE_DIR", None)
				else:
					os.environ["COPILOT_FIXTURE_DIR"] = previous

			self.assertFalse(denied["ok"])
			self.assertFalse(mismatch["ok"])
			self.assertFalse(unpaid["ok"])
			self.assertEqual(success["status"], "associated")
			self.assertEqual(period["status"], "open")
			self.assertEqual(period_retry["status"], "already_open")
			self.assertFalse(analyst_denial["ok"])
			self.assertEqual(manager_change["status"], "changed")
			self.assertEqual(manager_retry["status"], "already_changed")


if __name__ == "__main__":
	unittest.main()