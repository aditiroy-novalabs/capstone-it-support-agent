"""Fixture-backed HRMS FastMCP server with independent scope checks."""

from __future__ import annotations

import json
import hashlib
import hmac
import os
import shutil
from pathlib import Path

from fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FIXTURE_DIR = Path(os.environ.get("COPILOT_FIXTURE_DIR", PROJECT_ROOT / "data" / "runtime-fixtures"))
FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
FIXTURE_PATH = FIXTURE_DIR / "hrms.json"
if not FIXTURE_PATH.exists():
	shutil.copyfile(PROJECT_ROOT / "design" / "samples" / "hrms.sample.json", FIXTURE_PATH)

mcp = FastMCP("hrms-demo")


def _employee(employee_id: str) -> dict | None:
	with (PROJECT_ROOT / "design" / "samples" / "employees.sample.json").open(encoding="utf-8") as source:
		data = json.load(source)
	return next((item for item in data["employees"] if item["employeeId"] == employee_id and item["active"]), None)


def _load() -> dict:
	with FIXTURE_PATH.open(encoding="utf-8") as source:
		data = json.load(source)
	if data.get("sampleOnly") is not True:
		raise ValueError("Fixture is not marked as synthetic")
	return data


def _trusted(employee_id: str, principal_signature: str) -> bool:
	secret = os.environ.get("COPILOT_MCP_SHARED_SECRET", "")
	expected = hmac.new(secret.encode("utf-8"), employee_id.encode("utf-8"), hashlib.sha256).hexdigest()
	return bool(secret) and hmac.compare_digest(expected, principal_signature)


@mcp.tool
def hrms_change_employee_manager(employee_id: str, principal_signature: str, target_employee_id: str, new_manager_id: str) -> str:
	"""Change a synthetic reporting manager after HR/CXO and cycle validation."""
	requester = _employee(employee_id)
	if not _trusted(employee_id, principal_signature) or requester is None or not isinstance(requester.get("role"), str) or not requester["role"] or not (
		(requester["department"] == "HR" and requester["role"] in {"HR Specialist", "HR Manager"})
		or requester["department"] == "CXO"
	):
		return json.dumps({"ok": False, "reason": "not_authorized"})
	data = _load()
	target = next((item for item in data["employees"] if item["employeeId"] == target_employee_id and item["active"]), None)
	manager = next((item for item in data["employees"] if item["employeeId"] == new_manager_id and item["active"]), None)
	if target is None or manager is None or target_employee_id == new_manager_id:
		return json.dumps({"ok": False, "reason": "invalid_employee_or_manager"})
	if target["managerId"] == new_manager_id:
		return json.dumps({"ok": True, "status": "already_changed", "demo": True})
	chain_id = new_manager_id
	while chain_id is not None:
		if chain_id == target_employee_id:
			return json.dumps({"ok": False, "reason": "reporting_cycle"})
		chain_person = next((item for item in data["employees"] if item["employeeId"] == chain_id), None)
		chain_id = chain_person["managerId"] if chain_person else None
	target["managerId"] = new_manager_id
	data.setdefault("managerChanges", []).append({"employeeId": target_employee_id, "managerId": new_manager_id})
	with FIXTURE_PATH.open("w", encoding="utf-8") as destination:
		json.dump(data, destination, indent=2)
	return json.dumps({"ok": True, "status": "changed", "demo": True})


if __name__ == "__main__":
	mcp.run()