"""Embedding adapter using OpenAI when configured and stable local hashing offline."""

from __future__ import annotations

import hashlib
import os
import re

import numpy as np

from config.settings import load_environment


DIMENSION = 384


def _hash_embed(text: str) -> np.ndarray:
	vector = np.zeros(DIMENSION, dtype=np.float32)
	terms = re.findall(r"[a-z0-9]+", text.casefold())
	for term in terms + [f"{left}_{right}" for left, right in zip(terms, terms[1:])]:
		digest = hashlib.blake2b(term.encode("utf-8"), digest_size=8).digest()
		value = int.from_bytes(digest[:4], "little") % DIMENSION
		sign = 1.0 if digest[4] & 1 else -1.0
		vector[value] += sign
	norm = np.linalg.norm(vector)
	if norm:
		vector /= norm
	return vector


def embed_documents(texts: list[str], backend: str | None = None) -> np.ndarray:
	load_environment()
	use_openai = backend == "openai" or (backend is None and os.environ.get("OPENAI_API_KEY"))
	if use_openai and os.environ.get("OPENAI_API_KEY"):
		try:
			from langchain_openai import OpenAIEmbeddings

			return np.asarray(OpenAIEmbeddings(
				model=os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
				base_url=os.environ.get("OPENAI_BASE_URL") or None,
			).embed_documents(texts), dtype=np.float32)
		except Exception:
			raise
	return np.vstack([_hash_embed(text) for text in texts]) if texts else np.empty((0, DIMENSION), dtype=np.float32)


def embed_query(text: str, backend: str | None = None) -> np.ndarray:
	load_environment()
	if (backend == "openai" or (backend is None and os.environ.get("OPENAI_API_KEY"))) and os.environ.get("OPENAI_API_KEY"):
		from langchain_openai import OpenAIEmbeddings

		return np.asarray([OpenAIEmbeddings(
			model=os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
			base_url=os.environ.get("OPENAI_BASE_URL") or None,
		).embed_query(text)], dtype=np.float32)
	return _hash_embed(text).reshape(1, -1)
