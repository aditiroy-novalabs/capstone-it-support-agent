"""Extract approved synthetic PDF knowledge books into the runtime corpus."""

from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path

from pypdf import PdfReader

CODE_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = CODE_ROOT / "knowledge" / "raw"
ARTICLE_FILE = CODE_ROOT / "knowledge" / "approved_articles.json"
SOURCES = {
	"KB-FINANCE_erp_knowledge_base.pdf": ("Finance", ["Finance", "CXO"]),
	"KB-HR_hrms_knowledge_base.pdf": ("HR", ["HR", "CXO"]),
	"KB-SALES_salesforce_knowledge_base.pdf": ("Sales", ["Sales", "CXO"]),
	"KB-IT_support_knowledge_base.pdf": ("IT", ["Finance", "HR", "Sales", "CXO"]),
}


def ingest_approved_pdfs() -> list[dict]:
	documents = []
	for filename, (department, audience) in SOURCES.items():
		path = RAW_DIR / filename
		reader = PdfReader(path)
		text = " ".join((page.extract_text() or "") for page in reader.pages)
		text = "".join(character for character in text if character in "\t\n\r" or (ord(character) >= 32 and ord(character) != 127))
		text = re.sub(r"\s+", " ", text).strip()
		header = re.search(r"Source ID:\s*(KB-[A-Z-]+)\s*\|\s*Version:\s*([0-9.]+)\s*\|\s*Status:\s*Approved synthetic demo content", text)
		governance = re.search(r"Owner:\s*(.*?)\s*\|\s*Effective:\s*(\d{4}-\d{2}-\d{2})\s*\|\s*Review:\s*(\d{4}-\d{2}-\d{2})", text)
		classification = re.search(r"Content classification:\s*([^|.]+)", text)
		if not header or not governance or not classification:
			raise ValueError(f"Approved KB metadata missing or invalid in {filename}")
		source_id, version = header.groups()
		owner, effective_date, review_date = governance.groups()
		if source_id != f"KB-{department.upper()}":
			raise ValueError(f"Unexpected source ID in {filename}")
		documents.append({
			"source_id": source_id,
			"title": f"{department} Knowledge Base",
			"version": version,
			"department": department,
			"canonical_path": f"knowledge/raw/{filename}",
			"owner": owner,
			"content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
			"effective_date": effective_date,
			"review_date": review_date,
			"document_type": "how_to",
			"access_classification": classification.group(1).strip(),
			"audience": audience,
			"approved": True,
			"lifecycle_status": "active",
			"text": text,
		})
	ARTICLE_FILE.write_text(json.dumps(documents, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
	return documents


if __name__ == "__main__":
	documents = ingest_approved_pdfs()
	print(f"Ingested {len(documents)} approved knowledge books into {ARTICLE_FILE}")