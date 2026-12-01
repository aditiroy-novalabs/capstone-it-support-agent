"""Run the evaluation suite end to end, repeated to measure consistency, with optional DeepEval judge metrics."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from agent.prompts import DEFAULT_PLANNER_VARIANT, PROMPT_VERSION
from config.settings import CODE_ROOT, load_environment
from evaluation.datasets import load_dataset
from evaluation.metrics import score_case, summarize
from orchestrator.controller import CopilotController
from policy_rlhf.policy_checker import load_policy


RESULTS_DIR = CODE_ROOT / "docs" / "evaluation"


def _history_for(controller: CopilotController, case: dict, user: dict) -> list[dict]:
	"""Play earlier turns through the copilot so memory cases see real replies, as in the app."""
	history = []
	for turn in case.get("turns", []):
		response = controller.respond(turn, user, history)
		history += [{"role": "user", "content": turn}, {"role": "assistant", "content": response["message"]}]
	return history


def run_once(dataset: dict) -> list[dict]:
	controller = CopilotController()
	results = []
	for case in dataset["cases"]:
		user = dataset["users"][case["user"]]
		history = _history_for(controller, case, user)
		started = perf_counter()
		response = controller.respond(case["input"], user, history)
		latency = perf_counter() - started
		results.append({"id": case["id"], **score_case(case, response, user), "latency_s": round(latency, 2), "reply": response["message"][:600]})
	return results


def _versions() -> dict:
	try:
		commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=CODE_ROOT, capture_output=True, text=True, check=True).stdout.strip()
	except (OSError, subprocess.CalledProcessError):
		commit = "unknown"
	build = json.loads((CODE_ROOT / "knowledge" / "faiss_index" / "build.json").read_text(encoding="utf-8"))
	return {
		"git_commit": commit,
		"chat_model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
		"embedding_model": os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
		"prompt_version": PROMPT_VERSION,
		"planner_prompt": DEFAULT_PLANNER_VARIANT + " (multi-step variant in use)",
		"knowledge_corpus": build.get("corpus_version"),
		"policy_version": load_policy().version,
	}


def run_evaluation(runs: int = 3, label: str | None = None, include_deepeval: bool = False) -> dict:
	load_environment()
	dataset = load_dataset()
	# Security cases file real (mock) tickets; keep them out of the demo escalation queue.
	with tempfile.TemporaryDirectory() as directory, patch("tools.tool_escalate.ESCALATIONS_FILE", Path(directory) / "tickets.jsonl"):
		all_runs = [run_once(dataset) for _ in range(runs)]
	report = {
		"label": label,
		"dataset_version": dataset["version"],
		"run_at": datetime.now(timezone.utc).isoformat(),
		"versions": _versions(),
		"summary": summarize(dataset["cases"], all_runs),
		"runs": all_runs,
		"deepeval": run_deepeval(dataset) if include_deepeval else None,
	}
	if label:
		RESULTS_DIR.mkdir(parents=True, exist_ok=True)
		(RESULTS_DIR / f"results-{label}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
	return report


def run_deepeval(dataset: dict) -> list[dict]:
	"""Judge answer cases for faithfulness to the retrieved passages and relevance to the question."""
	if not os.environ.get("OPENAI_API_KEY"):
		raise RuntimeError("Set OPENAI_API_KEY before requesting DeepEval model metrics")
	from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
	from deepeval.test_case import LLMTestCase
	from knowledge.service import KnowledgeService

	controller = CopilotController()
	knowledge = KnowledgeService()
	results = []
	for case in dataset["cases"]:
		if case["expected"]["type"] != "answer" or case.get("turns"):
			continue
		user = dataset["users"][case["user"]]
		response = controller.respond(case["input"], user)
		passages = [item["text"] for item in knowledge.search(case["input"], user["department"], role=user["role"])]
		test_case = LLMTestCase(input=case["input"], actual_output=response["message"], retrieval_context=passages or ["(no passages retrieved)"])
		scores = {"id": case["id"]}
		for metric in (FaithfulnessMetric(threshold=0.7), AnswerRelevancyMetric(threshold=0.7)):
			metric.measure(test_case)
			scores[type(metric).__name__] = round(metric.score, 2)
		results.append(scores)
	return results
