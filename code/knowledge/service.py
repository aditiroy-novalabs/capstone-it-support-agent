"""Department-scoped search over reviewed local How-To and support articles."""

from __future__ import annotations

import json
from pathlib import Path

from tool_retrieval.document_loader import load_documents
from tool_retrieval.retriever import AuthorizedRetriever


ARTICLE_FILE = Path(__file__).resolve().parent / "approved_articles.json"
class KnowledgeService:
	def __init__(self, article_file: Path = ARTICLE_FILE) -> None:
		self._article_file = article_file
		self._retriever = AuthorizedRetriever(Path(__file__).resolve().parent / "faiss_index")

	def search(self, query: str, department: str, limit: int = 3, role: str | None = None) -> list[dict]:
		try:
			articles = load_documents(self._article_file)
		except (OSError, json.JSONDecodeError, ValueError):
			return []
		matches = self._retriever.search(query, department, articles, limit, role)
		return [
			{"text": item["text"], "citation": {"source_id": item["source_id"], "title": item["title"], "version": item["version"]}}
			for item in matches
		]
