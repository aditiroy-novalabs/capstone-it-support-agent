"""Immutable trusted request context sourced only from authentication."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4


@dataclass(frozen=True)
class RequestContext:
	interaction_id: str
	employee_id: str
	name: str
	department: str
	role: str

	@classmethod
	def from_authenticated_session(cls, user: dict) -> RequestContext:
		required = ("employee_id", "name", "department", "role")
		if any(not isinstance(user.get(key), str) or not user[key] for key in required):
			raise ValueError("Authenticated session is missing required identity claims")
		if user["department"] not in {"Finance", "HR", "Sales", "CXO"}:
			raise ValueError("Authenticated session has no approved department scope")
		return cls(
			interaction_id=uuid4().hex,
			employee_id=user["employee_id"],
			name=user["name"],
			department=user["department"],
			role=user["role"],
		)
