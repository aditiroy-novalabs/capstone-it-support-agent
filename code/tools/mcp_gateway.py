"""Configured stdio MCP client exposing only reviewed fixture-server tools."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import secrets
import sys
from pathlib import Path
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

CODE_ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = CODE_ROOT / "mcp" / "servers"
SERVERS = {
	"salesforce": SERVER_DIR / "salesforce_server.py",
	"erp": SERVER_DIR / "erp_server.py",
	"hrms": SERVER_DIR / "hrms_server.py",
}
ALLOWED_TOOLS = {
	"salesforce": {"associate_lead_opportunity", "convert_quote_to_order"},
	"erp": {"erp_reporting_period", "erp_generate_balance_sheet"},
	"hrms": {"hrms_change_employee_manager"},
}
_MCP_SHARED_SECRET = secrets.token_hex(32)


def _sign_principal(employee_id: str) -> str:
	return hmac.new(_MCP_SHARED_SECRET.encode("utf-8"), employee_id.encode("utf-8"), hashlib.sha256).hexdigest()


async def _call_tool(system_name: str, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
	if system_name not in SERVERS or tool_name not in ALLOWED_TOOLS[system_name]:
		raise ValueError("MCP server or tool is not allowlisted")
	env = {
		"PATH": os.environ.get("PATH", ""),
		"PYTHONPATH": "",
		"COPILOT_MCP_SHARED_SECRET": _MCP_SHARED_SECRET,
	}
	if os.environ.get("COPILOT_FIXTURE_DIR"):
		env["COPILOT_FIXTURE_DIR"] = os.environ["COPILOT_FIXTURE_DIR"]
	transport = StdioTransport(sys.executable, [str(SERVERS[system_name])], env=env, cwd=str(CODE_ROOT))
	async with Client(transport, timeout=15) as client:
		result = await client.call_tool(tool_name, arguments)
	if result.is_error:
		return {"ok": False, "reason": "mcp_call_failed"}
	for item in result.content:
		if item.type == "text":
			try:
				value = json.loads(item.text)
			except json.JSONDecodeError:
				continue
			if isinstance(value, dict):
				return value
	return {"ok": False, "reason": "invalid_mcp_response"}


def call_tool(system_name: str, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
	"""Call one explicitly allowlisted tool through its local stdio MCP server."""
	call_arguments = dict(arguments)
	employee_id = call_arguments.get("employee_id")
	if not isinstance(employee_id, str):
		return {"ok": False, "reason": "missing_authenticated_principal"}
	call_arguments["principal_signature"] = _sign_principal(employee_id)
	return asyncio.run(_call_tool(system_name, tool_name, call_arguments))