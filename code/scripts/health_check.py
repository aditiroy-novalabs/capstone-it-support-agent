"""Check that every dependency the copilot needs is configured and reachable, without printing secrets."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from time import perf_counter

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from config.settings import Settings, load_environment


def check_configuration() -> str:
	settings = Settings.from_environment()
	key = "set" if settings.openai_api_key else "missing (offline mode: rules and keyword search only)"
	return f"environment={settings.environment}, model={settings.openai_model}, API key {key}"


def check_model() -> str:
	from agent.core_agent import ChatModel

	started = perf_counter()
	reply = ChatModel().invoke("Reply with the single word OK.", "Health check")
	return f"responded '{reply.strip()[:10]}' in {int((perf_counter() - started) * 1000)} ms"


def check_embeddings() -> str:
	from tool_retrieval.embedder import embed_query

	started = perf_counter()
	vector = embed_query("health check")
	return f"{vector.shape[1]}-dimension vector in {int((perf_counter() - started) * 1000)} ms"


def check_knowledge() -> str:
	from tool_retrieval.document_loader import load_documents

	documents = load_documents(CODE_ROOT / "knowledge" / "approved_articles.json")
	if not documents:
		raise RuntimeError("no approved documents; run scripts/build_faiss_index.py")
	indexes = []
	for department in ("finance", "hr", "sales", "cxo"):
		directory = CODE_ROOT / "knowledge" / "faiss_index"
		if not (directory / f"{department}.faiss").exists():
			raise RuntimeError(f"missing {department} index; run scripts/build_faiss_index.py")
		chunks = len(json.loads((directory / f"{department}.metadata.json").read_text(encoding="utf-8")))
		backend = (directory / f"{department}.backend").read_text(encoding="utf-8").strip()
		indexes.append(f"{department}={chunks} chunks/{backend}")
	return f"{len(documents)} books; " + ", ".join(indexes)


def check_policy() -> str:
	from policy_rlhf.policy_checker import load_policy

	policy = load_policy()
	return f"version {policy.version}, {len(policy.rules)} rule(s)"


def check_directory() -> str:
	data = json.loads((CODE_ROOT.parent / "design" / "samples" / "employees.sample.json").read_text(encoding="utf-8"))
	return f"{sum(item.get('active') is True for item in data['employees'])} active synthetic employees"


def check_mcp_servers() -> str:
	from fastmcp import Client
	from fastmcp.client.transports import StdioTransport
	from tools.mcp_gateway import ALLOWED_TOOLS, SERVERS

	async def tools_for(name: str) -> set[str]:
		transport = StdioTransport(sys.executable, [str(SERVERS[name])], env={"PATH": os.environ.get("PATH", "")}, cwd=str(CODE_ROOT))
		async with Client(transport, timeout=15) as client:
			return {tool.name for tool in await client.list_tools()}

	results = []
	for name in SERVERS:
		exposed = asyncio.run(tools_for(name))
		if exposed != ALLOWED_TOOLS[name]:
			raise RuntimeError(f"{name} exposes {sorted(exposed)}, expected {sorted(ALLOWED_TOOLS[name])}")
		results.append(f"{name}: {len(exposed)} tools")
	return ", ".join(results)


def check_logs() -> str:
	path = Settings.from_environment().log_path
	path.parent.mkdir(parents=True, exist_ok=True)
	with path.open("a", encoding="utf-8"):
		pass
	return f"writable: {path.relative_to(CODE_ROOT) if path.is_relative_to(CODE_ROOT) else path}"


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--offline", action="store_true", help="Skip the checks that call the model provider")
	arguments = parser.parse_args()
	load_environment()
	online = not arguments.offline and bool(os.environ.get("OPENAI_API_KEY"))
	checks = [
		("Configuration", check_configuration, True),
		("Language model", check_model, online),
		("Embeddings", check_embeddings, online),
		("Knowledge base and indexes", check_knowledge, True),
		("Action policy", check_policy, True),
		("Employee directory", check_directory, True),
		("MCP servers", check_mcp_servers, True),
		("Log file", check_logs, True),
	]
	failures = 0
	print("| Check | Status | Detail |\n|---|---|---|")
	for name, check, enabled in checks:
		if not enabled:
			print(f"| {name} | SKIPPED | offline mode |")
			continue
		try:
			print(f"| {name} | OK | {check()} |")
		except Exception as error:
			failures += 1
			print(f"| {name} | FAILED | {type(error).__name__}: {str(error)[:120]} |")
	print(f"\n{'All checks passed.' if not failures else f'{failures} check(s) failed.'}")
	sys.exit(1 if failures else 0)


if __name__ == "__main__":
	main()
