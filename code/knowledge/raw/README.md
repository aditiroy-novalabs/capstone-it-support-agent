# Approved Source Documents

Place only owner-approved, versioned knowledge documents here. Do not use personal examples, secrets, or unapproved policy content. Repository metadata and access rules are defined in `../../../design/03-knowledge-and-rag.md`.

## Approved synthetic knowledge books

These PDFs are the source of truth for the local demo corpus. They include source/version, owner, audience, classification, and review metadata; they are synthetic training material, not official company policy or production guidance.

| File | Scope and audience | Source/version | Coverage |
|---|---|---|---|
| `KB-FINANCE_erp_knowledge_base.pdf` | Finance employees and CXO | `KB-FINANCE` v2.0 | ERP role matrix, reporting periods, reports, close activities, escalation and safe handling |
| `KB-HR_hrms_knowledge_base.pdf` | HR employees and CXO | `KB-HR` v2.0 | HRMS role matrix, reporting-line changes, employee lifecycle, privacy and escalation |
| `KB-SALES_salesforce_knowledge_base.pdf` | Sales employees and CXO | `KB-SALES` v2.0 | Salesforce role matrix, lead/opportunity, quote/order, forecasting and escalation |
| `KB-IT_support_knowledge_base.pdf` | All authenticated employees | `KB-IT` v1.0 | Identity self-service, access requests, application support, VPN, software, security and escalation |

Build from `code/` with `python scripts/build_faiss_index.py`. The command validates and extracts the PDFs into `knowledge/approved_articles.json`, then rebuilds department-partitioned FAISS indexes. IT articles are included for Finance, HR, Sales, and CXO; each domain book remains restricted to its stated audience. Do not regenerate these owner-provided PDFs from the legacy demo-PDF generator.
