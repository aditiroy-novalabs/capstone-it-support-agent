"""Fixture-backed demo authentication for the Streamlit application."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


EMPLOYEE_FIXTURE = (
	Path(__file__).resolve().parents[2]
	/ "design"
	/ "samples"
	/ "employees.sample.json"
)


@dataclass(frozen=True)
class AuthenticatedUser:
	"""Minimum trusted employee identity retained for the active session."""

	employee_id: str
	name: str
	department: str
	role: str
	manager_id: str | None

	@classmethod
	def from_session(cls, values: dict[str, Any]) -> AuthenticatedUser:
		return cls(**values)

	def to_session(self) -> dict[str, Any]:
		return asdict(self)


def authenticate(
	employee_id: str,
	password: str,
	fixture_path: Path = EMPLOYEE_FIXTURE,
) -> AuthenticatedUser | None:
	"""Return an active synthetic employee only when the demo credentials match."""
	if not employee_id or not password or password != employee_id:
		return None

	try:
		with fixture_path.open(encoding="utf-8") as fixture_file:
			fixture = json.load(fixture_file)
	except (OSError, json.JSONDecodeError):
		return None

	if not isinstance(fixture, dict) or fixture.get("sampleOnly") is not True:
		return None

	employees = fixture.get("employees")
	if not isinstance(employees, list):
		return None

	for employee in employees:
		if (
			isinstance(employee, dict)
			and employee.get("employeeId") == employee_id
			and employee.get("active") is True
		):
			name = employee.get("name")
			department = employee.get("department")
			role = employee.get("role")
			if not all(isinstance(value, str) and value for value in (name, department, role)):
				return None
			manager_id = employee.get("managerId")
			if manager_id is not None and not isinstance(manager_id, str):
				return None
			return AuthenticatedUser(
				employee_id=employee_id,
				name=name,
				department=department,
				role=role,
				manager_id=manager_id,
			)
	return None