"""Department/audience/lifecycle filtering before FAISS similarity search."""

from __future__ import annotations

import re

from tool_retrieval.faiss_store import FaissStore
from tool_retrieval.chunker import chunk_documents
from knowledge.authorization import authorized_documents


SCOPE = {
	"Finance": {"shared", "IT", "Finance"},
	"HR": {"shared", "IT", "HR"},
	"Sales": {"shared", "IT", "Sales"},
	"CXO": {"shared", "IT", "Finance", "HR", "Sales", "CXO"},
}
IT_QUERY_TERMS = (
	"password", "passphrase", "mfa", "multi-factor", "sspr", "unlock account", "account locked",
	"sign-in", "sign in", "sso", "vpn", "software center", "software catalog", "install software",
	"servicenow", "service now", "service desk", "phishing", "security incident", "lost device",
	"stolen device", "it support",
)


def _requested_knowledge_domain(query: str) -> str | None:
	text = query.casefold()
	if "transfer" in text and any(term in text for term in ("employee", "team", "department", "workday")):
		return "HR"
	return None


class AuthorizedRetriever:
	def __init__(self, index_directory):
		self._store = FaissStore(index_directory)

	def search(self, query: str, department: str, documents: list[dict], limit: int = 3, role: str | None = None) -> list[dict]:
		eligible = authorized_documents(documents, department, role)
		requested_domain = _requested_knowledge_domain(query)
		if requested_domain:
			eligible = [item for item in eligible if item.get("department") == requested_domain]
			if not eligible:
				return []
		chunks = chunk_documents(eligible)
		is_it_request = any(
			re.search(
				r"(?<![a-z0-9])" + r"\s+".join(re.escape(word) for word in term.split()) + r"(?![a-z0-9])",
				query.casefold(),
			)
			for term in IT_QUERY_TERMS
		)
		search_limit = len(chunks) if is_it_request else limit
		matches = self._store.search_persisted(query, department.casefold(), chunks, search_limit)
		if is_it_request:
			matches = [item for item in matches if item.get("department") == "IT"]
		return matches[:limit]
