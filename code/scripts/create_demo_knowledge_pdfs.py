"""Generate legacy synthetic PDFs outside the approved raw knowledge source directory."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "knowledge" / "generated-demo-legacy"

DOCUMENTS = [
	{
		"filename": "sales_salesforce_workflows.pdf",
		"source_id": "KB-SALES-001",
		"department": "Sales",
		"title": "Salesforce Demo Workflows",
		"sections": [
			("Purpose and scope", [
				"This synthetic guide explains the Sales workflows available in the Enterprise IT Support Copilot capstone demo. It is sample How-To content for local retrieval testing, not an official Salesforce operating policy.",
				"The demo can associate a lead with an opportunity and convert an eligible paid quote into a demo order. All changes are made only to a local synthetic fixture copy.",
			]),
			("Associate a lead with an opportunity", [
				"Ask the copilot to associate a lead with an opportunity and include both record IDs, for example: Associate lead L-100 with opportunity O-200.",
				"Before any change, the demo checks that both records exist, their account IDs match, their owner IDs match, and the pair is not already associated. If any check fails, no association is written.",
				"Review the exact lead and opportunity IDs displayed in the pending action. Select Confirm and execute only when the pair is correct. Cancel leaves the fixture unchanged. A repeated request for an existing association is treated as already complete.",
			]),
			("Convert a quote to an order", [
				"Ask to convert a quote and provide its ID, for example: Convert quote Q-300 to an order.",
				"The quote must be approved, payment status must be exactly Paid, and its account must match the linked opportunity. Pending payment, a missing record, or failed eligibility checks block the change.",
				"Review and confirm the pending action. The demo creates at most one fixture order for each quote and reports only the result returned by the fixture server. It does not contact Salesforce or create a real order.",
			]),
			("Supported and unsupported requests", [
				"Sales employees may use the Salesforce demo workflows. Finance and HR employees are not authorized for Salesforce transactions; CXO employees may access the workflow subject to the same record checks and confirmation.",
				"Changing an opportunity owner is not a supported direct transaction. Use the configured manager support route instead. Do not enter passwords, tokens, customer secrets, or unnecessary personal data into chat.",
			]),
		],
	},
	{
		"filename": "finance_erp_reporting_howto.pdf",
		"source_id": "KB-FINANCE-001",
		"department": "Finance",
		"title": "Finance ERP Reporting How-To",
		"sections": [
			("Purpose and scope", [
				"This synthetic guide describes reporting-period and balance-sheet examples for the Enterprise IT Support Copilot capstone demo. It is sample retrieval content, not an official accounting policy or substitute for Finance review.",
				"All operations use local synthetic ERP fixture data. No live ERP connection or financial reporting system is involved.",
			]),
			("Open a reporting period", [
				"Ask to open a reporting period and provide its ID, for example: Open ERP reporting period FY26-P12.",
				"Only a Finance Manager or a CXO-role employee may open or close a period. The target period must currently be not_open, and its prior period must be closed.",
				"Review the period ID and operation in the pending action, then confirm. A missing period, incorrect status, or open prior period blocks the write. Repeating a completed open request reports that the period is already open.",
			]),
			("Close a reporting period", [
				"Ask to close an open period by its ID, for example: Close ERP reporting period FY26-P12.",
				"The period must be open, reconciliations must be complete, and approval must be recorded in the synthetic close checklist. The server independently enforces the Finance Manager/CXO role rule and the checklist.",
				"Confirm only after reviewing the target. If a prerequisite is missing, no fixture change is made. A closed period is not closed again by a repeated request.",
			]),
			("Generate a balance sheet", [
				"Ask for a balance sheet for a closed period, for example: Generate a balance sheet for FY26-P10.",
				"Any Finance role, including Finance Analyst, and any CXO role may request this read/report operation. The period must exist and be closed.",
				"The fixture computes assets, liabilities, and equity from synthetic account balances. A report is returned only if total assets equal total liabilities plus equity. The response is a demo result, not a published financial statement.",
			]),
			("Access and safe use", [
				"Finance users may use ERP workflows but not Salesforce or HRMS transaction tools. CXO may access the three demo systems, subject to operation-specific checks. Other departments are denied.",
				"The copilot cannot approve accounting entries or bypass reconciliations. For actual reporting questions, follow the organization's approved Finance process and consult the accountable reviewer.",
			]),
		],
	},
	{
		"filename": "hr_hrms_manager_change_howto.pdf",
		"source_id": "KB-HR-001",
		"department": "HR",
		"title": "HRMS Demo: Change a Reporting Manager",
		"sections": [
			("Purpose and scope", [
				"This synthetic guide describes the manager-change example available in the Enterprise IT Support Copilot capstone demo. It is sample How-To content for retrieval testing, not an official HR policy or employment decision.",
				"The workflow updates only a local synthetic HRMS fixture. It does not connect to a live HR system or expose employee records in chat.",
			]),
			("Request a manager change", [
				"An authorized HR or CXO employee can request a manager change by naming the synthetic target employee ID and new manager ID. For example: Change employee 4001 manager to 1001.",
				"Both target and manager must exist and be active. An employee cannot be their own manager, and the change cannot create a cycle in the reporting chain. The server checks these rules immediately before the fixture update.",
				"Review the proposed target and manager IDs in the pending action. Confirm only when the references are correct. Cancel makes no change. Repeating a completed manager change reports that the target already has that manager.",
			]),
			("Access boundaries", [
				"HR employees may use the HRMS demo workflow. Finance and Sales employees are not authorized for HRMS transactions. CXO employees may use the workflow but remain subject to all target validation and confirmation checks.",
				"The demonstration reports only a normalized success or safe failure; it does not display additional HR profile details. Do not paste employee records, health or compensation details, passwords, MFA codes, or other secrets into chat.",
			]),
			("When a request cannot proceed", [
				"A missing or inactive employee, self-management, reporting cycle, or unauthorized department blocks the operation before fixture mutation. Correct the synthetic reference or use the organization's approved HR support process.",
				"A How-To answer alone does not authorize a transaction. The authenticated role gate, server-side checks, and explicit confirmation are required for every supported change.",
			]),
		],
	},
]


def build_pdf(document: dict) -> None:
	styles = getSampleStyleSheet()
	styles.add(ParagraphStyle(name="DocTitle", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#174a5b"), spaceAfter=16))
	styles.add(ParagraphStyle(name="SectionHeading", parent=styles["Heading2"], textColor=colors.HexColor("#174a5b"), spaceBefore=12, spaceAfter=6))
	styles.add(ParagraphStyle(name="DocBody", parent=styles["BodyText"], leading=15, spaceAfter=8))
	output_path = OUTPUT_DIR / document["filename"]
	story = [
		Paragraph(document["title"], styles["DocTitle"]),
		Paragraph(f"Department scope: {document['department']} | Source ID: {document['source_id']} | Version: 1.0 | Status: Approved synthetic demo content", styles["BodyText"]),
		Paragraph("Audience: authenticated demo users in the listed department and CXO demo users. Content classification: internal synthetic training data.", styles["BodyText"]),
		Paragraph("Owner: Capstone demo knowledge set | Effective: 2026-10-05 | Review: 2027-10-05", styles["BodyText"]),
		Spacer(1, 0.15 * inch),
	]
	for heading, paragraphs in document["sections"]:
		story.append(Paragraph(heading, styles["SectionHeading"]))
		for text in paragraphs:
			story.append(Paragraph(text, styles["DocBody"]))
	SimpleDocTemplate(
		str(output_path),
		pagesize=letter,
		title=document["title"],
		author="Enterprise IT Support Copilot Capstone Demo",
		subject=f"{document['department']} synthetic How-To; source {document['source_id']}; version 1.0",
		leftMargin=0.75 * inch,
		rightMargin=0.75 * inch,
		topMargin=0.7 * inch,
		bottomMargin=0.7 * inch,
	).build(story)
	print(output_path)


def main() -> None:
	OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
	for document in DOCUMENTS:
		build_pdf(document)


if __name__ == "__main__":
	main()