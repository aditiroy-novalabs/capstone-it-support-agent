"""Fixture-backed ERP FastMCP server with server-side Finance role checks."""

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
FIXTURE_PATH = FIXTURE_DIR / "erp.json"
if not FIXTURE_PATH.exists():
	shutil.copyfile(PROJECT_ROOT / "design" / "samples" / "erp.sample.json", FIXTURE_PATH)

mcp = FastMCP("erp-demo")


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


def _authorized(employee_id: str, period_operation: bool = False) -> bool:
	employee = _employee(employee_id)
	if employee is None:
		return False
	department = employee.get("department")
	role = employee.get("role")
	if not isinstance(role, str) or not role:
		return False
	if period_operation:
		return department == "CXO" or (department == "Finance" and role == "Finance Manager")
	return (department == "Finance" and role in {"Finance Analyst", "Finance Manager"}) or department == "CXO"


def _trusted(employee_id: str, principal_signature: str) -> bool:
	secret = os.environ.get("COPILOT_MCP_SHARED_SECRET", "")
	expected = hmac.new(secret.encode("utf-8"), employee_id.encode("utf-8"), hashlib.sha256).hexdigest()
	return bool(secret) and hmac.compare_digest(expected, principal_signature)


def _save(data: dict) -> None:
	with FIXTURE_PATH.open("w", encoding="utf-8") as target:
		json.dump(data, target, indent=2)


@mcp.tool
def erp_reporting_period(employee_id: str, principal_signature: str, operation: str, period_id: str) -> str:
	"""Open or close a synthetic reporting period after role and state validation."""
	if not _trusted(employee_id, principal_signature) or operation not in {"open", "close"} or not _authorized(employee_id, period_operation=True):
		return json.dumps({"ok": False, "reason": "not_authorized_or_invalid_operation"})
	data = _load()
	period = next((item for item in data["periods"] if item["periodId"] == period_id), None)
	if period is None:
		return json.dumps({"ok": False, "reason": "period_not_found"})
	if operation == "open":
		if period["status"] == "open":
			return json.dumps({"ok": True, "status": "already_open", "demo": True})
		prior = next((item for item in data["periods"] if item["periodId"] == period["priorPeriodId"]), None)
		if period["status"] != "not_open" or (prior is not None and prior["status"] != "closed"):
			return json.dumps({"ok": False, "reason": "period_prerequisite_failed"})
		period["status"] = "open"
	else:
		if period["status"] == "closed":
			return json.dumps({"ok": True, "status": "already_closed", "demo": True})
		checklist = period.get("closeChecklist", {})
		if period["status"] != "open" or not all(checklist.get(key) is True for key in ("reconciliationsComplete", "approvalRecorded")):
			return json.dumps({"ok": False, "reason": "period_prerequisite_failed"})
		period["status"] = "closed"
	_save(data)
	return json.dumps({"ok": True, "status": period["status"], "demo": True})


@mcp.tool
def erp_generate_balance_sheet(employee_id: str, principal_signature: str, period_id: str) -> str:
	"""Generate a balanced synthetic report for a closed period."""
	if not _trusted(employee_id, principal_signature) or not _authorized(employee_id):
		return json.dumps({"ok": False, "reason": "not_authorized"})
	data = _load()
	period = next((item for item in data["periods"] if item["periodId"] == period_id), None)
	if period is None or period["status"] != "closed":
		return json.dumps({"ok": False, "reason": "period_not_closed_or_missing"})
	totals = {category: sum(item["amountMinor"] for item in data["accountBalances"] if item["category"] == category) for category in ("asset", "liability", "equity")}
	if totals["asset"] != totals["liability"] + totals["equity"]:
		return json.dumps({"ok": False, "reason": "balance_check_failed"})
	return json.dumps({"ok": True, "status": "generated", "period": period_id, "totals_minor": totals, "demo": True})


if __name__ == "__main__":
	mcp.run()