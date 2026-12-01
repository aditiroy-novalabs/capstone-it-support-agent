"""Tests for bounded multi-step plans and short-term conversation memory."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from agent.memory import MAX_MESSAGE_LENGTH, MAX_TURNS, project_history
from agent.planner import WorkflowPlanningAgent
from agent.knowledge_support import KnowledgeSupportAgent
from session.planning import MAX_PLAN_STEPS, cancel_remaining, current_step, new_plan, record_result


class FakeModel:
	def __init__(self, steps: list[dict]) -> None:
		self.reply = json.dumps({"steps": steps})
		self.prompts: list[str] = []

	def invoke(self, system_prompt: str, user_prompt: str, stage: str | None = None) -> str:
		self.prompts.append(user_prompt)
		return self.reply


def planner_with(steps: list[dict]) -> WorkflowPlanningAgent:
	planner = WorkflowPlanningAgent()
	planner._model = FakeModel(steps)
	return planner


CONVERT = {"tool": "convert_quote_to_order", "arguments": {"quote_id": "Q-300"}}


class PlanStateTests(unittest.TestCase):
	def test_plan_size_is_bounded(self) -> None:
		with self.assertRaises(ValueError):
			new_plan([CONVERT] * (MAX_PLAN_STEPS + 1))
		with self.assertRaises(ValueError):
			new_plan([])

	def test_steps_run_in_order_and_failure_stops_the_plan(self) -> None:
		plan = new_plan([CONVERT, CONVERT, CONVERT])
		self.assertEqual(current_step(plan), 0)
		record_result(plan, True)
		self.assertEqual(current_step(plan), 1)
		record_result(plan, False)
		self.assertIsNone(current_step(plan))
		self.assertEqual([step["status"] for step in plan["steps"]], ["completed", "failed", "not run"])

	def test_cancel_leaves_completed_steps_unchanged(self) -> None:
		plan = new_plan([CONVERT, CONVERT])
		record_result(plan, True)
		cancel_remaining(plan)
		self.assertEqual([step["status"] for step in plan["steps"]], ["completed", "cancelled"])


class MultiStepPlannerTests(unittest.TestCase):
	def test_ordered_steps_are_validated_and_returned(self) -> None:
		associate = {"tool": "associate_lead_opportunity", "arguments": {"lead_id": "L-100", "opportunity_id": "O-200"}}
		trace = planner_with([associate, CONVERT]).plan_steps("Associate lead L-100 with opportunity O-200, then convert quote Q-300")
		self.assertEqual([step.tool for step in trace.steps], ["associate_lead_opportunity", "convert_quote_to_order"])

	def test_plan_over_the_step_budget_is_rejected_whole(self) -> None:
		trace = planner_with([CONVERT] * (MAX_PLAN_STEPS + 1)).plan_steps("Convert quote Q-300 four times")
		self.assertEqual(trace.steps, ())
		self.assertIn("exceeds", trace.outcome)

	def test_one_invalid_step_rejects_the_whole_plan(self) -> None:
		invented = {"tool": "convert_quote_to_order", "arguments": {"quote_id": "Q-999"}}
		trace = planner_with([CONVERT, invented]).plan_steps("Convert quote Q-300 and my other quote")
		self.assertEqual(trace.steps, ())
		self.assertIsNone(trace.proposal)

	def test_reference_is_resolved_from_memory_but_not_without_it(self) -> None:
		history = [{"role": "user", "content": "What happens when quote Q-300 is converted?"}]
		planner = planner_with([CONVERT])
		self.assertEqual(planner.plan_steps("ok, convert it", history).proposal.arguments, {"quote_id": "Q-300"})
		self.assertIn("Q-300", planner._model.prompts[-1])
		self.assertIsNone(planner.plan_steps("ok, convert it").proposal)

	def test_reference_from_an_assistant_reply_is_not_accepted(self) -> None:
		history = [
			{"role": "user", "content": "How do I convert a quote to an order?"},
			{"role": "assistant", "content": "Ask, for example: Convert quote Q-300 to an order."},
		]
		self.assertIsNone(planner_with([CONVERT]).plan_steps("ok, do it", history).proposal)


class FollowUpRewriteTests(unittest.TestCase):
	def test_follow_up_is_rewritten_and_the_rewrite_is_used_for_search_and_drafting(self) -> None:
		agent = KnowledgeSupportAgent()
		searches, drafted = [], []
		passage = {"text": "Payment status must be exactly Paid.", "citation": {"source_id": "KB-SALES", "title": "Sales", "version": "2.0"}}
		agent._knowledge.search = lambda query, department, role=None: searches.append(query) or ([] if len(searches) == 1 else [passage])
		agent._composer.standalone_question = lambda question, history: "What happens if a quote is not paid?"
		agent._composer.compose_grounded = lambda question, matches, history, max_words=None: drafted.append(question) or "Blocked [KB-SALES]"
		history = [{"role": "user", "content": "How do I convert a quote to an order?"}, {"role": "assistant", "content": "Steps..."}]
		result = agent.answer("and what if it isn't paid?", "Sales", "Sales Manager", history)
		self.assertIn("What happens if a quote is not paid?", searches[1])
		self.assertEqual(drafted, ["What happens if a quote is not paid?"])
		self.assertEqual(result["citations"][0]["source_id"], "KB-SALES")


class MemoryProjectionTests(unittest.TestCase):
	def test_history_is_bounded_and_truncated(self) -> None:
		messages = [{"role": "user", "content": f"message {index} " + "x" * 2000, "citations": []} for index in range(20)]
		projected = project_history(messages)
		self.assertEqual(len(projected), MAX_TURNS)
		self.assertTrue(projected[-1]["content"].startswith("message 19"))
		self.assertTrue(all(len(item["content"]) <= MAX_MESSAGE_LENGTH for item in projected))
		self.assertEqual(set(projected[0]), {"role", "content"})


if __name__ == "__main__":
	unittest.main()
