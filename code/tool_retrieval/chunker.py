"""Chunk approved documents and retain provenance on every chunk."""

from __future__ import annotations


def chunk_documents(documents: list[dict], chunk_size: int = 900, overlap: int = 120) -> list[dict]:
	if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
		raise ValueError("Invalid chunk size or overlap")
	chunks = []
	for document in documents:
		text = document["text"]
		start = 0
		while start < len(text):
			end = min(start + chunk_size, len(text))
			chunk = dict(document)
			chunk["chunk_id"] = f"{document['source_id']}:{start}"
			chunk["text"] = text[start:end]
			chunks.append(chunk)
			if end == len(text):
				break
			start = end - overlap
	return chunks
