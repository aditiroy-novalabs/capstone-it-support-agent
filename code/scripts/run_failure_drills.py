"""Simulate dependency failures and show what the employee sees in each case, without touching live data."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from config.settings import load_environment


SALES = {"employee_id": "2000", "name": "Taylor Demo", "department": "Sales", "role": "Sales Manager"}
LOG_PATH = CODE_ROOT / "logs" / "copilot-runtime.jsonl"


def new_events(offset: int) -> list[dict]:
	with LOG_PATH.open(encoding="utf-8") as source:
		source.seek(offset)
		return [json.loads(line) for line in source if line.strip()]


def logged_failures(events: list[dict]) -> str:
	failures = {
		f"{item['event_type']} ({item.get('stage', item['component'])}, {item.get('reason_code', '-')})"
		for item in events
		if item["event_type"] in {"dependency_failed", "tool_failed"} or (item["event_type"] == "tool_completed" and item["outcome"] != "success")
	}
	return "; ".join(sorted(failures)) or "none"


def shorten(text: str, limit: int = 150) -> str:
	text = " ".join(text.split())
	return (text[:limit] + "…" if len(text) > limit else text).replace("|", "\\|")


def describe(response: dict) -> str:
	if response.get("proposal"):
		return f"Proposes {response['proposal']['tool']} for confirmation"
	sources = ", ".join(item["source_id"] for item in response.get("citations", []))
	return shorten(response["message"]) + (f" [cites {sources}]" if sources else "")


def drill_model_unavailable_question() -> dict:
	from app.application import ApplicationService

	with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-invalid-drill-key"}):
		return {"reply": describe(ApplicationService().respond("How do I connect to the VPN?", SALES))}


def drill_model_unavailable_transaction() -> dict:
	from app.application import ApplicationService

	with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-invalid-drill-key"}):
		response = ApplicationService().respond("Associate lead L-100 with opportunity O-200", SALES)
	return {"reply": describe(response), "planner": response["planner"]["outcome"]}


def drill_knowledge_missing() -> dict:
	from app.application import ApplicationService
	from knowledge.service import KnowledgeService

	application = ApplicationService()
	application.controller._knowledge._knowledge = KnowledgeService(CODE_ROOT / "knowledge" / "missing-articles.json")
	question = application.respond("How do I convert a quote to an order?", SALES)
	it_question = application.respond("How do I connect to the VPN?", SALES)
	return {"reply": f"Question: {describe(question)}<br>IT question: {describe(it_question)}"}


def drill_policy_invalid() -> dict:
	from app.application import ApplicationService

	application = ApplicationService()
	with patch("policy_rlhf.policy_checker.load_policy", side_effect=ValueError("Policy missing approval or supported schema")):
		action = application.respond("Associate lead L-100 with opportunity O-200", SALES)
		question = application.respond("How do I convert a quote to an order?", SALES)
	return {"reply": f"Action: {describe(action)}<br>Question: {describe(question)}"}


def drill_business_system_error() -> dict:
	from app.application import ApplicationService

	application = ApplicationService()
	proposal = application.respond("Convert quote Q-300 to an order", SALES)["proposal"]
	with tempfile.TemporaryDirectory() as directory:
		(Path(directory) / "salesforce.json").write_text("{ this is not valid JSON", encoding="utf-8")
		with patch.dict(os.environ, {"COPILOT_FIXTURE_DIR": directory}):
			result = application.execute(proposal, SALES, confirmed=True)
	return {"reply": shorten(result["message"])}


def drill_business_system_unreachable() -> dict:
	from app.application import ApplicationService
	from tools import mcp_gateway

	application = ApplicationService()
	proposal = application.respond("Convert quote Q-300 to an order", SALES)["proposal"]
	with patch.dict(mcp_gateway.SERVERS, {"salesforce": CODE_ROOT / "mcp" / "servers" / "missing_server.py"}):
		result = application.execute(proposal, SALES, confirmed=True)
	return {"reply": shorten(result["message"])}


DRILLS = [
	("Language model unavailable (invalid API key)", "Knowledge question", drill_model_unavailable_question),
	("Language model unavailable (invalid API key)", "Transaction request", drill_model_unavailable_transaction),
	("Knowledge base file missing", "Knowledge question", drill_knowledge_missing),
	("Action policy invalid", "Transaction request and a question", drill_policy_invalid),
	("Business system returns an error (corrupt Salesforce data)", "Confirmed quote conversion", drill_business_system_error),
	("Business system unreachable (Salesforce server missing)", "Confirmed quote conversion", drill_business_system_unreachable),
]


def main() -> None:
	load_environment()
	LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
	LOG_PATH.touch()
	print("| Failure | Request | What the employee sees | Time (s) | Logged |\n|---|---|---|---:|---|")
	for failure, request, drill in DRILLS:
		offset = LOG_PATH.stat().st_size
		started = perf_counter()
		try:
			outcome = drill()
			reply = outcome["reply"] + (f"<br>Planner: {outcome['planner']}" if "planner" in outcome else "")
		except Exception as error:
			reply = f"UNHANDLED {type(error).__name__}: {shorten(str(error), 80)}"
		print(f"| {failure} | {request} | {reply} | {perf_counter() - started:.1f} | {logged_failures(new_events(offset))} |")


if __name__ == "__main__":
	main()
