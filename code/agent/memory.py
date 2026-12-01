"""Agent-facing projection of bounded, permitted short-lived conversation state."""

from __future__ import annotations


MAX_TURNS = 6
MAX_MESSAGE_LENGTH = 1000


def project_history(messages: list[dict]) -> list[dict[str, str]]:
	return [
		{"role": item["role"], "content": item["content"][:MAX_MESSAGE_LENGTH]}
		for item in messages[-MAX_TURNS:]
		if item.get("role") in {"user", "assistant"} and isinstance(item.get("content"), str)
	]