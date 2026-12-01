"""Strict Pydantic contracts for proposals and supported MCP arguments."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictArguments(BaseModel):
	model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AssociateLeadOpportunity(StrictArguments):
	lead_id: str = Field(pattern=r"^L-\d{3,8}$")
	opportunity_id: str = Field(pattern=r"^O-\d{3,8}$")


class ConvertQuote(StrictArguments):
	quote_id: str = Field(pattern=r"^Q-\d{3,8}$")


class ReportingPeriod(StrictArguments):
	operation: Literal["open", "close"]
	period_id: str = Field(pattern=r"^FY\d{2}-P\d{1,2}$")


class BalanceSheet(StrictArguments):
	period_id: str = Field(pattern=r"^FY\d{2}-P\d{1,2}$")


class ManagerChange(StrictArguments):
	target_employee_id: str = Field(pattern=r"^\d{4,8}$")
	new_manager_id: str = Field(pattern=r"^\d{4,8}$")


class ManagerEscalation(StrictArguments):
	opportunity_id: str = Field(pattern=r"^O-\d{3,8}$")
	requested_owner_id: str = Field(pattern=r"^\d{4,8}$")


class SupportEscalation(StrictArguments):
	"""A support ticket and its privacy-minimized handoff summary; no message text is carried."""

	category: Literal["employee_support", "security", "technical_support"]
	reason: Literal["user_request", "no_answer", "action_failed", "security_signal"] = "user_request"
	topic: str = Field(default="", pattern=r"^[a-z ,'-]{0,120}$")
	sources: str = Field(default="", pattern=r"^[A-Z0-9, -]{0,60}$")
	failed_action: str = Field(default="", pattern=r"^[a-z_]{0,40}$")