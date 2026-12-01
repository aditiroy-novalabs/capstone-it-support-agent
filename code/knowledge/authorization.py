"""Department, audience, classification, and lifecycle retrieval filters."""

from __future__ import annotations


DEPARTMENT_SCOPE = {
	"Finance": {"shared", "IT", "Finance"},
	"HR": {"shared", "IT", "HR"},
	"Sales": {"shared", "IT", "Sales"},
	"CXO": {"shared", "IT", "Finance", "HR", "Sales", "CXO"},
}


def authorized_documents(documents: list[dict], department: str, role: str | None = None) -> list[dict]:
	allowed = DEPARTMENT_SCOPE.get(department, set())
	if not allowed:
		return []
	return [
		item for item in documents
		if item.get("approved") is True
		and item.get("department") in allowed
		and item.get("lifecycle_status", "active") == "active"
		and department in item.get("audience", [department, "CXO"])
		and (not item.get("roles") or role in item["roles"])
	]