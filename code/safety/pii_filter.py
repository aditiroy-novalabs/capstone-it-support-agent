"""PII/secret detection and deterministic output masking boundary."""

from __future__ import annotations

import json
import re
from pathlib import Path


EMPLOYEE_FILE = Path(__file__).resolve().parents[2] / "design" / "samples" / "employees.sample.json"
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d .()-]{7,}\d)(?!\w)")


def _employee_values() -> tuple[set[str], set[str]]:
	try:
		with EMPLOYEE_FILE.open(encoding="utf-8") as source:
			employees = json.load(source).get("employees", [])
	except (OSError, json.JSONDecodeError):
		return set(), set()
	return (
		{item["name"] for item in employees if isinstance(item.get("name"), str)},
		{item["employeeId"] for item in employees if isinstance(item.get("employeeId"), str)},
	)


def mask_pii(text: str, allowed_name: str | None = None, allowed_department: str | None = None) -> str:
	"""Mask common direct identifiers and synthetic directory PII outside profile display."""
	masked = EMAIL.sub("[email masked]", text)
	masked = PHONE.sub("[phone masked]", masked)
	names, employee_ids = _employee_values()
	for name in sorted(names - ({allowed_name} if allowed_name else set()), key=len, reverse=True):
		masked = re.sub(re.escape(name), "[name masked]", masked, flags=re.IGNORECASE)
	for employee_id in employee_ids:
		masked = re.sub(rf"(?<!\w){re.escape(employee_id)}(?!\w)", "[employee ID masked]", masked)
	return masked


def contains_sensitive_output(text: str) -> bool:
	return bool(EMAIL.search(text) or PHONE.search(text))