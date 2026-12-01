"""Optional minimized feedback intake; raw comments and answer text are never persisted."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from safety.pii_filter import mask_pii


FEEDBACK_FILE = Path(__file__).resolve().parents[1] / "data" / "feedback" / "feedback_store.jsonl"
REASONS = {"helpful", "incorrect", "too_long", "unsafe", "stale", "privacy", "other"}
ROUTES = {"knowledge", "transaction", "declined", "other"}
STOP_WORDS = {
	"about", "after", "again", "also", "and", "are", "before", "being", "can", "could", "does", "doing", "for", "from",
	"have", "how", "into", "isn't", "just", "know", "much", "need", "please", "should", "that", "the", "their", "them",
	"then", "there", "this", "what", "when", "where", "which", "while", "will", "with", "would", "your",
}


def topic_terms(question: str, limit: int = 8) -> list[str]:
	"""Reduce a question to a few lowercase topic words; record IDs, numbers and masked PII are dropped."""
	text = re.sub(r"\[[^\]]*masked\]", " ", mask_pii(question))
	words = re.findall(r"[a-z][a-z'-]{3,}", text.casefold())
	return list(dict.fromkeys(word for word in words if word not in STOP_WORDS))[:limit]


def submit_feedback(rating: int, reason: str, context: dict | None = None, path: Path = FEEDBACK_FILE) -> str:
	"""Store a rating for one answer with only the metadata needed to review it later."""
	if rating not in {1, 2, 3, 4, 5} or reason not in REASONS:
		raise ValueError("Unsupported feedback rating or reason")
	context = context or {}
	route = context.get("route") if context.get("route") in ROUTES else "other"
	item = {
		"feedback_id": uuid4().hex,
		"timestamp": datetime.now(timezone.utc).isoformat(),
		"rating": rating,
		"reason": reason,
		"route": route,
		"sources": [str(source)[:40] for source in context.get("sources", [])][:4],
		"topic_terms": topic_terms(context.get("question", "")),
		"policy_version": str(context.get("policy_version", ""))[:20],
	}
	path.parent.mkdir(parents=True, exist_ok=True)
	with path.open("a", encoding="utf-8") as destination:
		destination.write(json.dumps(item, separators=(",", ":")) + "\n")
	return item["feedback_id"]


def load_feedback(path: Path = FEEDBACK_FILE) -> list[dict]:
	if not path.exists():
		return []
	with path.open(encoding="utf-8") as source:
		return [json.loads(line) for line in source if line.strip()]
