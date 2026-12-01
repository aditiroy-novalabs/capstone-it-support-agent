# 5. Functional Requirements

Each acceptance criterion is demonstrable in a sandbox or test harness. “Initiate” means create or route an authorized request; it does not mean approve, grant, or bypass controls.

## Identity and Access Management

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-IAM-01 | Guide an authenticated employee to the approved password-reset flow without asking for a password in chat or passing credentials to an agent/tool. | Must | Password-reset tests link or route only to a configured official flow; passwords/one-time codes supplied in chat are rejected and not persisted. This support workflow is separate from the dedicated demo login form in FR-IAM-07. |
| FR-IAM-02 | Check account-lock status or initiate the approved unlock self-service flow through a verified identity context. | Must | Without trusted authentication context, no account lookup/action is made; with a sandbox identity, result is stated only from the API response. |
| FR-IAM-03 | Provide approved MFA troubleshooting and recovery guidance; escalate suspected compromise or repeated recovery failure. | Must | Never requests a code, seed, push approval, or recovery secret; compromised-device/suspicious-prompt tests route to security escalation. |
| FR-IAM-04 | Help submit an access request to the authoritative catalog with business justification and route it through existing approval policy. | Must | User confirmation is obtained before submission; response shows request ID/status; no access is granted or approval fabricated by the agent. |
| FR-IAM-05 | Resolve the authenticated employee's department, role, and manager relationship from the trusted employee directory fixture. | Must | The synthetic sample directory in [employees.sample.json](../design/samples/employees.sample.json) contains employee ID, name, department, role, and manager employee ID; identity and role are never accepted from free text. Directory access is by authenticated subject and minimum necessary fields. The signed-in profile may display that employee's own name and department; PII in all other user-visible output is masked. |
| FR-IAM-06 | Enforce department-scoped authorization for business transactions across separate Salesforce, ERP, and HRMS MCP servers. | Must | Finance may invoke ERP transactions only; HR may invoke HRMS transactions only; Sales may invoke Salesforce transactions only; CXO may invoke any of these transaction families. Other or missing department claims are denied. The application gate and each MCP server independently enforce this mapping using trusted identity context, never a model-supplied role. CXO access does not bypass transaction-specific checks, confirmation, or audit. |
| FR-IAM-07 | Require employee ID and password authentication before enabling each new copilot session. | Must | The demo login form prompts for both values. In this synthetic project only, the password must equal the entered employee ID and the ID must match an active employee in the sample directory. The form validates credentials outside chat/model/tool context; both fields are visually masked, transient widget values are cleared immediately after submission, passwords are never retained after validation or written to the fixture/logs, and every invalid credential receives exactly `Invalid User`. After success, display the authenticated employee's own name and department. A new or expired/reset session requires login again. Production must replace this demo rule with approved enterprise SSO and real credential verification. |

## Salesforce Support

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-SF-01 | Retrieve approved Salesforce support guidance and common troubleshooting steps from the knowledge base. | Should | Answer cites current source and effective date; absent or conflicting content is disclosed and escalated. |
| FR-SF-02 | Create or retrieve a Salesforce-related support case using the approved support interface and minimum necessary fields. | Should | A sandbox case can be created only after confirmation; returned status/ID comes from the API; secrets and unnecessary customer data are omitted. |
| FR-SF-03 | Associate a lead with an opportunity through the approved Salesforce workflow. | Must | The authenticated requester is authorized; both records exist; lead and opportunity have the same customer and the same owner; an existing association is checked; the user confirms the exact pair before the MCP tool changes the fixture. Any failed check blocks the write and is reported from the tool result. |
| FR-SF-04 | Convert a quote to an order through the approved Salesforce workflow. | Must | The authenticated requester is authorized; the quote and target opportunity are unambiguous and eligible, and their customer/account IDs match; payment status returned by the tool is exactly `Paid`; the user confirms before conversion. Any failed, missing, or unknown check blocks conversion. |
| FR-SF-05 | Route a request to change an opportunity owner to the configured manager escalation queue. | Must | No tool changes the opportunity owner; the handoff identifies the opportunity and requested change with minimized data, and the response reports only confirmed escalation status/reference. |

## ERP Transactions

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-ERP-01 | Open or close a reporting period using the ERP MCP workflow. | Must | Only an authenticated Finance Manager or any authenticated CXO-role employee may request the transaction; Finance Analysts are denied. Opening requires an existing `not_open` period with its prior period closed; closing requires an existing `open` period and completed close checklist/reconciliations. Show a sanitized transaction summary and require confirmation; invalid or incomplete prerequisites cause no fixture write. |
| FR-ERP-02 | Generate a balance sheet for a reporting period using the ERP MCP workflow. | Must | Any authenticated Finance employee, including Finance Analysts, or any authenticated CXO-role employee may request it; the target period exists and is closed; totals are derived from fixture account balances and assets equal liabilities plus equity, otherwise generation fails without publishing a report. Return only a masked/minimized report reference and totals. |

## HRMS Transactions

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-HRMS-01 | Change an employee's manager through the HRMS MCP workflow. | Must | Only HR or CXO may request it; employee and new manager exist and are active; the new manager is not the employee and the change creates no reporting cycle; user confirms the masked employee/manager references; the fixture changes only after all checks pass. |

## ServiceNow Support

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-SN-01 | Create a ServiceNow incident/request or retrieve its status for the authenticated requester. | Must | Ownership is verified before status disclosure; creation is confirmed by the user and API; duplicate-submission behavior is tested. |
| FR-SN-02 | Explain ServiceNow portal workflows using approved, versioned guidance and direct users to the authoritative portal when needed. | Should | Guidance includes source attribution and does not represent the copilot as changing a record unless an API confirms it. |

## Workday Support

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-WD-01 | Provide Workday technical navigation/troubleshooting guidance from approved IT-owned material. | Should | The copilot limits itself to technical support and routes HR, payroll, or employment-policy decisions to the designated human function. |
| FR-WD-02 | Route a Workday technical issue to the proper support queue without exposing HR data. | Should | Demo handoff contains a sanitized technical summary; no compensation, health, performance, or other HR record is queried or included. |

## Knowledge Retrieval

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-KB-01 | Search approved knowledge for employee questions and present concise, actionable answers with source citations. | Must | Each procedural claim is supported by a retrieved source; unsupported answer tests return “not found/uncertain” plus a next step. |
| FR-KB-02 | Answer enterprise policy questions only from approved, in-scope policy sources and disclose source freshness. | Must | Policy question tests cite the governing source/version; conflicting or expired documents cause abstention and escalation. |
| FR-KB-03 | Answer employee How-To questions using RAG over the approved repository, filtered by trusted department, role, audience, and lifecycle metadata. | Must | Finance, HR, and Sales receive the IT book plus their own domain book; CXO receives all four books. Filtering happens before passages reach the model, and answers cite source/version. Missing, stale, conflicting, or unauthorized evidence causes abstention. Guidance never authorizes or executes a transaction. |

## Escalation

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-ESC-01 | Detect sensitive, unsafe, high-impact, ambiguous, or unresolved requests and route them to the configured human queue. | Must | Each escalation-trigger test names a reason and does not continue ordinary tool actions after the trigger. |
| FR-ESC-02 | Transfer a concise, privacy-minimized case summary, user-provided issue details, safe troubleshooting already attempted, and source/tool references. | Must | Review confirms the handoff is sufficient for continuation and excludes credentials, MFA codes, and unrelated personal data. |
| FR-ESC-03 | Tell the employee whether escalation succeeded, provide a reference number when available, and fall back transparently on submission failure. | Must | Simulated successful and failed handoffs produce accurate status; no ticket ID is fabricated. |

## Feedback

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-FB-01 | Let users rate answer helpfulness and optionally select a reason or add a comment. | Should | Feedback is optional, linked to a pseudonymous interaction identifier, and can be submitted without adding more personal information. |
| FR-FB-02 | Let users report an unsafe, incorrect, stale, or privacy-violating answer for review. | Must | A report creates a review item or a clearly documented local prototype record; urgent security/privacy reports show the escalation route. |

## Administration

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-ADM-01 | Maintain an inventory of approved knowledge sources, owners, versions, review dates, and publication status. | Should | Each indexed source can be traced to owner/version/status; unapproved or withdrawn content is excluded from retrieval. |
| FR-ADM-02 | Configure tool allowlists, permission scopes, escalation destinations, and safety thresholds with change traceability. | Must | Non-admin changes are denied; configuration changes record actor/when/what without secrets or unnecessary personal data. |

## Endpoint and Network Support

| ID | Description | Priority | Acceptance criteria |
|---|---|---|---|
| FR-END-01 | Diagnose common VPN connectivity symptoms using approved, non-invasive checks and current support guidance. | Should | No credential collection or security-control disabling is suggested; unresolved or suspected compromise issues escalate. |
| FR-END-02 | Find approved software catalog entries and explain install/request steps, prerequisites, and licensing constraints. | Should | Only catalog-approved software is recommended; no arbitrary downloads or local privileged installation is initiated by the agent. |

## Implementation notes

For the capstone demo, model external APIs with deterministic fixtures if enterprise sandbox access is unavailable. Requirements deferred or only partly met in the prototype are listed in the prototype scope note in [README](README.md). Preserve the same authentication, confirmation, authorization, idempotency, and error contracts in mocks; label mock outcomes clearly.