"""FAISS vector index adapter; caller must scope documents before search."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from time import perf_counter
from typing import Any

import faiss
import numpy as np

from config.settings import load_environment
from monitoring.logging_config import log_event
from tool_retrieval.embedder import embed_documents, embed_query


# Minimum cosine similarity for a chunk to count as evidence. Measured on the demo corpus with
# text-embedding-3-small: unrelated questions scored at most 0.34, answerable ones about 0.40 or higher.
MIN_SIMILARITY = {"openai": 0.35}


class FaissStore:
	def __init__(self, directory: Path):
		self.directory = directory

	def build(self, documents: list[dict[str, Any]], scope: str) -> None:
		load_environment()
		self.directory.mkdir(parents=True, exist_ok=True)
		backend = "openai" if __import__("os").environ.get("OPENAI_API_KEY") else "local-hash"
		vectors = embed_documents([item["text"] for item in documents], backend)
		index = faiss.IndexFlatIP(vectors.shape[1])
		if len(vectors):
			index.add(vectors)
		faiss.write_index(index, str(self.directory / f"{scope}.faiss"))
		with (self.directory / f"{scope}.metadata.json").open("w", encoding="utf-8") as target:
			json.dump(documents, target, indent=2)
		(self.directory / f"{scope}.backend").write_text(backend, encoding="utf-8")

	def search(self, query: str, documents: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
		if not documents:
			return []
		vectors = embed_documents([item["text"] for item in documents])
		index = faiss.IndexFlatIP(vectors.shape[1])
		index.add(vectors)
		query_vector = embed_query(query)
		if query_vector.shape[1] != vectors.shape[1]:
			return []
		scores, indices = index.search(query_vector, min(limit, len(documents)))
		return [documents[index_id] for score, index_id in zip(scores[0], indices[0]) if index_id >= 0 and score > 0]

	@staticmethod
	def _search_lexically(query: str, documents: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
		stop_words = {"a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "is", "it", "me", "my", "of", "the", "to", "what", "with"}
		query_terms = set(re.findall(r"[a-z0-9]+", query.casefold())) - stop_words
		if not query_terms or not documents:
			return []
		tokenized = [re.findall(r"[a-z0-9]+", item["text"].casefold()) for item in documents]
		document_frequency = {
			term: sum(term in set(tokens) for tokens in tokenized)
			for term in query_terms
		}
		average_length = sum(map(len, tokenized)) / len(tokenized)
		scored = []
		for document, tokens in zip(documents, tokenized):
			length = len(tokens)
			term_counts = {term: tokens.count(term) for term in query_terms}
			score = 0.0
			for term, frequency in term_counts.items():
				if frequency:
					inverse_frequency = math.log(1 + (len(documents) - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5))
					score += inverse_frequency * frequency * 2.2 / (frequency + 1.2 * (0.25 + 0.75 * length / average_length))
			if score > 0:
				scored.append((score, document))
		scored.sort(key=lambda pair: pair[0], reverse=True)
		return [document for _, document in scored[:limit]]

	def search_persisted(self, query: str, scope: str, fallback_documents: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
		"""Vector search over the department index; if the index or embedding service fails, use keyword search."""
		started = perf_counter()
		try:
			matches = self._search_vectors(query, scope, fallback_documents, limit)
		except Exception:
			log_event("dependency_failed", "knowledge", "failed", "index_unavailable", int((perf_counter() - started) * 1000), "embedding")
			matches = self._search_lexically(query, fallback_documents, limit)
		log_event("retrieval_completed", "knowledge", "success" if matches else "no_hit", None, int((perf_counter() - started) * 1000), "retrieval")
		return matches

	def _search_vectors(self, query: str, scope: str, fallback_documents: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
		index_path = self.directory / f"{scope}.faiss"
		metadata_path = self.directory / f"{scope}.metadata.json"
		backend_path = self.directory / f"{scope}.backend"
		if not all(path.exists() for path in (index_path, metadata_path, backend_path)):
			self.build(fallback_documents, scope)
		try:
			index = faiss.read_index(str(index_path))
			with metadata_path.open(encoding="utf-8") as source:
				documents = json.load(source)
			backend = backend_path.read_text(encoding="utf-8").strip()
			if [item.get("chunk_id", item.get("source_id")) for item in documents] != [item.get("chunk_id", item.get("source_id")) for item in fallback_documents]:
				self.build(fallback_documents, scope)
				return self._search_vectors(query, scope, fallback_documents, limit)
			if backend == "openai" and not __import__("os").environ.get("OPENAI_API_KEY"):
				return self._search_lexically(query, fallback_documents, limit)
			query_vector = embed_query(query, backend)
			if query_vector.shape[1] != index.d:
				return []
			scores, indices = index.search(query_vector, min(limit, len(documents)))
			minimum = MIN_SIMILARITY.get(backend, 0.0)
			return [documents[index_id] for score, index_id in zip(scores[0], indices[0]) if index_id >= 0 and score > minimum]
		except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as error:
			raise RuntimeError("FAISS index unavailable") from error
