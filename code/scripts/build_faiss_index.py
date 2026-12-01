"""Build persistent FAISS indexes partitioned by trusted employee department."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
	sys.path.insert(0, str(CODE_ROOT))

from tool_retrieval.chunker import chunk_documents
from tool_retrieval.document_loader import load_documents
from tool_retrieval.faiss_store import FaissStore
from scripts.ingest_documents import ingest_approved_pdfs
from config.settings import load_environment


def main() -> None:
	load_environment()
	ingest_approved_pdfs()
	documents = load_documents(CODE_ROOT / "knowledge" / "approved_articles.json")
	chunks = chunk_documents(documents)
	store = FaissStore(CODE_ROOT / "knowledge" / "faiss_index")
	for department in ("Finance", "HR", "Sales", "CXO"):
		permitted_scopes = {"shared", "IT", department}
		if department == "CXO":
			permitted_scopes = {"shared", "IT", "Finance", "HR", "Sales", "CXO"}
		eligible = [item for item in chunks if item["department"] in permitted_scopes]
		store.build(eligible, department.casefold())
	metadata = {
		"corpus_version": "demo-2.0",
		"documents": len(documents),
		"chunks": len(chunks),
		"backend": "openai" if os.environ.get("OPENAI_API_KEY") else "local-hash",
		"departments": ["Finance", "HR", "Sales", "CXO"],
		"shared_sources": ["KB-IT"],
	}
	(CODE_ROOT / "knowledge" / "faiss_index" / "build.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
	print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
	main()