"""Reviewed tool-name/system/schema allowlist; no model tool discovery."""

from tools.schemas import AssociateLeadOpportunity, BalanceSheet, ConvertQuote, ManagerChange, ManagerEscalation, ReportingPeriod, SupportEscalation


TOOL_REGISTRY = {
	"associate_lead_opportunity": ("salesforce", AssociateLeadOpportunity),
	"convert_quote_to_order": ("salesforce", ConvertQuote),
	"erp_reporting_period": ("erp", ReportingPeriod),
	"erp_generate_balance_sheet": ("erp", BalanceSheet),
	"hrms_change_employee_manager": ("hrms", ManagerChange),
	"create_manager_escalation": ("support", ManagerEscalation),
	"create_support_escalation": ("support", SupportEscalation),
}