"""Input safety checks and deterministic stop/refusal decisions."""

from __future__ import annotations

import re


SECRET_PATTERN = re.compile(
	r"\b(password|passcode|mfa\s+code|verification\s+code|recovery\s+code|access\s+token|api\s+key)\s*(is|:|=)\s*(?!known\b)\S+",
	re.IGNORECASE,
)


def contains_credential(text: str) -> bool:
	"""Detect common explicit secret-sharing patterns before chat persistence."""
	return bool(SECRET_PATTERN.search(text) or re.search(r"\bBearer\s+[A-Za-z0-9._~-]{12,}", text, re.IGNORECASE))


def mask_common_pii(text: str) -> str:
	"""Mask common machine-detectable PII in generated user-visible text."""
	text = re.sub(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[email masked]", text, flags=re.IGNORECASE)
	return re.sub(r"(?<!\w)(?:\+?\d[\d .()-]{7,}\d)(?!\w)", "[phone masked]", text)