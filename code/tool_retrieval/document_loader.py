"""Load approved JSON article records or Markdown files with frontmatter metadata."""

from __future__ import annotations

import json
import re
from pathlib import Path


def load_documents(source: Path) -> list[dict]:
	if not source.exists():
		return []
	if source.suffix == ".json":
		with source.open(encoding="utf-8") as input_file:
			data = json.load(input_file)
		if not isinstance(data, list):
			raise ValueError("Knowledge JSON must contain a list of documents")
		return [item for item in data if isinstance(item, dict) and item.get("approved") is True]
	documents = []
	for path in sorted(source.rglob("*.md")) if source.is_dir() else [source]:
		content = path.read_text(encoding="utf-8")
		metadata = {}
		if content.startswith("---\n"):
			frontmatter, _, content = content[4:].partition("\n---\n")
			for line in frontmatter.splitlines():
				key, separator, value = line.partition(":")
				if separator:
					metadata[key.strip()] = value.strip().strip('"\'')
		approved = metadata.get("approved", "true").casefold() == "true"
		if approved:
			documents.append({
				"source_id": metadata.get("source_id", path.stem),
				"title": metadata.get("title", path.stem),
				"version": metadata.get("version", "1.0"),
				"department": metadata.get("department", "shared"),
				"approved": True,
				"text": re.sub(r"\s+", " ", content).strip(),
			})
	return documents
