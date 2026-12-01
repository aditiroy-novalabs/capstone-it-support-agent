"""Fixture-backed Salesforce FastMCP server; never connects to Salesforce."""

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
FIXTURE_PATH = FIXTURE_DIR / "salesforce.json"
if not FIXTURE_PATH.exists():
	shutil.copyfile(PROJECT_ROOT / "design" / "samples" / "salesforce.sample.json", FIXTURE_PATH)

mcp = FastMCP("salesforce-demo")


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


def _save(data: dict) -> None:
	with FIXTURE_PATH.open("w", encoding="utf-8") as target:
		json.dump(data, target, indent=2)


def _authorized(employee_id: str) -> bool:
	employee = _employee(employee_id)
	return employee is not None and isinstance(employee.get("role"), str) and bool(employee["role"]) and (
		(employee["department"] == "Sales" and employee["role"] in {"Sales Representative", "Sales Manager"})
		or employee["department"] == "CXO"
	)


def _trusted(employee_id: str, principal_signature: str) -> bool:
	secret = os.environ.get("COPILOT_MCP_SHARED_SECRET", "")
	expected = hmac.new(secret.encode("utf-8"), employee_id.encode("utf-8"), hashlib.sha256).hexdigest()
	return bool(secret) and hmac.compare_digest(expected, principal_signature)


@mcp.tool
def associate_lead_opportunity(employee_id: str, principal_signature: str, lead_id: str, opportunity_id: str) -> str:
	"""Associate fixture records after independently checking authorization and business rules."""
	if not _trusted(employee_id, principal_signature) or not _authorized(employee_id):
		return json.dumps({"ok": False, "reason": "not_authorized"})
	data = _load()
	lead = next((item for item in data["leads"] if item["id"] == lead_id), None)
	opportunity = next((item for item in data["opportunities"] if item["id"] == opportunity_id), None)
	if lead is None or opportunity is None:
		return json.dumps({"ok": False, "reason": "record_not_found"})
	if lead["accountId"] != opportunity["accountId"] or lead["ownerId"] != opportunity["ownerId"]:
		return json.dumps({"ok": False, "reason": "business_check_failed"})
	if opportunity_id in lead["opportunityIds"] or lead_id in opportunity["leadIds"]:
		return json.dumps({"ok": True, "status": "already_associated", "demo": True})
	lead["opportunityIds"].append(opportunity_id)
	opportunity["leadIds"].append(lead_id)
	_save(data)
	return json.dumps({"ok": True, "status": "associated", "demo": True})


@mcp.tool
def convert_quote_to_order(employee_id: str, principal_signature: str, quote_id: str) -> str:
	"""Convert a paid, eligible synthetic quote into one idempotent demo order."""
	if not _trusted(employee_id, principal_signature) or not _authorized(employee_id):
		return json.dumps({"ok": False, "reason": "not_authorized"})
	data = _load()
	quote = next((item for item in data["quotes"] if item["id"] == quote_id), None)
	if quote is None:
		return json.dumps({"ok": False, "reason": "record_not_found"})
	if quote["paymentStatus"] != "Paid" or quote["status"] != "Approved":
		return json.dumps({"ok": False, "reason": "payment_or_eligibility_check_failed"})
	opportunity = next((item for item in data["opportunities"] if item["id"] == quote["opportunityId"]), None)
	if opportunity is None or opportunity["accountId"] != quote["accountId"]:
		return json.dumps({"ok": False, "reason": "business_check_failed"})
	order = next((item for item in data["orders"] if item["quoteId"] == quote_id), None)
	if order is None:
		data["orders"].append({"id": f"ORD-{quote_id}", "quoteId": quote_id, "status": "Created"})
		_save(data)
	return json.dumps({"ok": True, "status": "created", "demo": True})


if __name__ == "__main__":
	mcp.run()