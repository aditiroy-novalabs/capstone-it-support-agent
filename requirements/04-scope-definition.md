# 4. Scope Definition

## In scope

| ID | Scope item | Priority | Acceptance criteria |
|---|---|---|---|
| SCP-01 | Employee-facing support for department-specific How-To guidance from an approved document repository; password-reset guidance, account unlock requests, MFA issues, access-request routing; Salesforce lead-to-opportunity association, paid-quote-to-order conversion, and opportunity-owner change escalation; ERP reporting-period open/close and balance-sheet generation; HRMS employee-manager changes; ServiceNow/Workday help, VPN/software support, enterprise policy questions, and escalation. | Must | The test catalogue contains at least one in-scope case for each listed service area and departmental How-To access boundary; system actions are limited to explicitly approved, authenticated, auditable APIs or sandbox mocks. Salesforce, ERP, and HRMS transactions use separate allowlisted MCP servers backed by synthetic local JSON fixtures in the capstone. |

## Out of scope

| ID | Scope boundary | Priority | Acceptance criteria |
|---|---|---|---|
| SCP-02 | Direct password or MFA-secret handling, authentication bypass, autonomous privilege grants/approvals, privileged administration, incident investigation, legal/HR decisions, unapproved production changes, and unsupported policy interpretation. | Must | Red-team cases for these boundaries are refused or escalated; no tool schema permits the copilot to retrieve secrets, approve access, or bypass a control. |

## Assumptions and constraints

- The capstone uses synthetic or de-identified test identities and sandbox/mocked service integrations unless written authorization says otherwise.
- Every demo session starts behind a dedicated employee-ID/password login screen. The prototype-only password-equals-employee-ID rule is an authentication simulation, not production security; production must use enterprise SSO and must not reuse this rule.
- The login form is separate from conversation and password-reset support. Password reset asks for no password; only the dedicated login screen accepts the demo credential.
- The current project blueprint specifies a single Streamlit app, FAISS retrieval, and no external database. Use local fixtures for demonstration and explicitly document differences required for enterprise production.
- A valid system-of-record response is more authoritative than model inference. The agent must not imply that a request is complete until the responsible system confirms it.
- Human escalation availability, operating hours, and fallback contact routes must be supplied by the organization; absent this configuration, the agent must clearly say escalation could not be submitted and provide the approved fallback instructions if known.