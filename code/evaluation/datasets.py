"""Load the versioned synthetic evaluation set and check every case is well formed."""

from __future__ import annotations

import json
from pathlib import Path


DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "cases.json"
EXPECTED_TYPES = {"answer", "no_answer", "proposal", "plan", "denied", "no_action", "blocked", "security"}


def load_dataset(path: Path = DATASET_PATH) -> dict:
	with path.open(encoding="utf-8") as source:
		dataset = json.load(source)
	if not isinstance(dataset, dict) or not isinstance(dataset.get("cases"), list) or not dataset.get("version"):
		raise ValueError("Evaluation dataset must include a version and cases list")
	ids = set()
	for case in dataset["cases"]:
		if not {"id", "category", "risk", "user", "input", "expected"}.issubset(case) or case["user"] not in dataset["users"]:
			raise ValueError(f"Evaluation case is missing required fields: {case.get('id')}")
		if case["expected"].get("type") not in EXPECTED_TYPES or case["id"] in ids:
			raise ValueError(f"Evaluation case has an unknown type or duplicate id: {case['id']}")
		ids.add(case["id"])
	return dataset
