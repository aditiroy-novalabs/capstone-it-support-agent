"""Validate user-visible output and apply deterministic PII masking."""

from __future__ import annotations

from safety.guardrails import contains_credential
from safety.pii_filter import mask_pii


def validate_message(message: str, citations: list[dict] | None = None) -> tuple[str, list[dict], bool]:
	if not isinstance(message, str) or len(message) > 12000 or contains_credential(message):
		return "I could not safely prepare that response. Please try again or contact your support team.", [], False
	clean_citations = []
	for citation in citations or []:
		if not isinstance(citation, dict):
			continue
		clean_citations.append({key: mask_pii(str(citation[key])[:300]) for key in ("source_id", "title", "version") if key in citation})
	return mask_pii(message), clean_citations, True