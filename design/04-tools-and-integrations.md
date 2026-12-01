# Tools and Integrations

## Purpose

Describe the contract for actions and system lookups. The model may propose arguments; application code owns validation and execution. Overall flow is in [Request Lifecycle](02-request-lifecycle.md); operational event handling is in [Observability and Logging](11-observability-logging.md).

## Tool catalog

| Tool | Prototype behavior | Hard boundary |
|---|---|---|
| `search_approved_knowledge` | Search the approved document repository using trusted department/audience filters and return cited passages plus source metadata. | Every authenticated user can retrieve IT guidance plus their own department's book; CXO can retrieve all four books. Apply access filters before passages reach the model. |
| `get_account_state` | Return minimal synthetic/sandbox lock or MFA enrollment state for a trusted subject. | Never accept free-text identity as proof or return passwords/recovery factors. |
| `start_account_recovery` | Start or link to an official recovery workflow and return authoritative status/reference. | Never set, retrieve, or disclose credentials or MFA factors. |
| `submit_access_request` | Submit a confirmed catalog request with minimum justification. | Does not approve or grant access. |
| `service_now_case` | Read an owned case or create a confirmed incident/request. | Verify requester ownership; idempotency/status reconciliation for creates. |
| `salesforce_support_case` | Read or create an approved technical support case. | Minimum fields; no unrelated customer-record disclosure. |
| `workday_it_support_route` | Route a technical Workday issue to IT support. | No HR, payroll, health, employment, or performance record lookup. |
| `diagnose_vpn_connectivity` | Use approved non-invasive diagnostic categories. | No credential collection, arbitrary commands, or disabling controls. |
| `search_software_catalog` | Find approved software and request/install guidance. | No arbitrary download URLs or privileged install action. |
| `create_support_escalation` | Submit a minimized handoff to the service desk or security queue. | No queue from model/free text; no fabricated submission/reference; the summary carries reason, topic words, sources checked and any failed action, never message text or identifiers. |
| `create_manager_escalation` | Submit an opportunity-owner change request to the manager review queue. | Never changes the owner; no fabricated submission/reference. |
| `salesforce_record_lookup` | Read the minimum synthetic lead, opportunity, or quote fields needed for checks. | MCP tool is tenant-scoped and requester-authorized; no broad record search or unnecessary payload. |
| `associate_lead_opportunity` | Associate a validated lead and opportunity in fixture state. | Server checks record existence, same customer, same owner, requester authorization, and no existing association; confirmation is required by the application. |
| `convert_quote_to_order` | Create a synthetic order from an eligible quote. | Server requires payment status exactly `Paid`, authorized requester, eligible quote, and idempotent conversion; confirmation is required by the application. |
| `employee_directory_lookup` | Resolve the current authenticated demo principal from the synthetic employee directory. | No unrestricted directory enumeration; returned employee PII is masked before user display. |
| `erp_reporting_period` | Open or close a synthetic ERP reporting period. | Finance Manager or any CXO role only; deny Finance Analysts; validate allowed state transition and prerequisites; require confirmation. |
| `erp_generate_balance_sheet` | Generate a synthetic balance sheet for a closed ERP period. | Finance Analyst, Finance Manager, or any CXO role; closed period and balanced fixture totals required. |
| `hrms_change_employee_manager` | Change a synthetic employee's manager. | HR Specialist, HR Manager, or any CXO role; validate active employees, prevent self-management/cycles, and require confirmation. |

These are interfaces, not authorization to connect to production. Use deterministic mocks unless a reviewed sandbox integration is approved. The IT KB is a shared retrieval source, not an IT MCP server: password/MFA recovery, access provisioning, privileged access, ServiceNow tickets, and broader HR/Sales/Finance procedures are not autonomous transactions in this demo.

**Prototype implementation status.** Seven tools are implemented: `associate_lead_opportunity`, `convert_quote_to_order`, `erp_reporting_period`, `erp_generate_balance_sheet`, `hrms_change_employee_manager`, `create_support_escalation` and `create_manager_escalation`. Knowledge search is implemented as the knowledge service rather than a callable tool. `get_account_state`, `start_account_recovery`, `submit_access_request`, `service_now_case`, `salesforce_support_case`, `workday_it_support_route`, `diagnose_vpn_connectivity` and `search_software_catalog` are not implemented: those topics are guidance-only from the IT knowledge book. `salesforce_record_lookup` and `employee_directory_lookup` are not separate tools; the write tools and the sign-in perform those checks internally.

## MCP integration boundary

The Model Context Protocol (MCP) is required for the Salesforce, ERP, and HRMS transaction tools in this capstone. A fixed allowlist contains three separate local FastMCP servers, each with its own synthetic JSON fixture store; no demo server connects to a live enterprise API. Other tools may remain in the in-process registry.

When enabled:

- Configure a fixed server allowlist and approved transport/endpoint. Do not let the model discover, select, or connect to arbitrary servers.
- Discover tool definitions only from configured servers, validate them against reviewed expected names and schemas, and expose only explicitly approved tools to the planner. Discovery is not authorization.
- Keep the existing application policy gate in front of every invocation. Bind the authenticated requester, department, role, resource scope, user confirmation, and purpose in application code; validate arguments and budgets before sending the call. Each server independently resolves/validates the trusted principal and enforces the same role-to-server policy.
- Treat server descriptions, tool results, and any MCP-provided resources as untrusted data. Apply retrieval authorization, injection handling, output checks, and PII masking just as for local sources.
- Keep server-side authentication and authorization in addition to client-side policy. For remote servers, require an approved secure transport and credential flow; for local stdio servers, constrain executable, arguments, environment, filesystem/network access, and process permissions.
- Do not enable server-initiated sampling or other capabilities unless separately reviewed and required. The server must not receive secrets or excess conversation context.
- Record only the allowlisted server/tool identifier, schema version, duration, normalized outcome, and opaque interaction correlation ID. Never log MCP arguments/results or authentication material by default; see [Observability and Logging](11-observability-logging.md).

MCP standardizes protocol exchange; it does not provide enterprise identity, authorization, server trust, data classification, or audit policy. An MCP server is a new trust boundary and requires integration-owner, security, and privacy review. Keep FAISS retrieval as the prototype's retrieval path; consider MCP resources for enterprise knowledge only if source authorization, lifecycle metadata, freshness, and provenance can be preserved end to end.

### Salesforce MCP demo setup

The Python MCP client uses a fixed local stdio FastMCP server entry and exposes only reviewed tool names/schemas. The server reads synthetic records from [salesforce.sample.json](samples/salesforce.sample.json); mutations apply only to an ignored local copy under `data/runtime-fixtures/` at the project root. No Salesforce API client, production endpoint, or Salesforce credential is configured. Invalid fixtures, unavailable server, unapproved server identity, or unknown tool schema fail closed and never trigger a real-API fallback.

An illustrative fixture file can use this shape (all IDs and values are synthetic):

```json
{
	"accounts": [{"id": "A-100"}],
	"leads": [{"id": "L-100", "accountId": "A-100", "ownerId": "U-200", "opportunityIds": []}],
	"opportunities": [{"id": "O-200", "accountId": "A-100", "ownerId": "U-200", "status": "Open", "leadIds": []}],
	"quotes": [{"id": "Q-300", "accountId": "A-100", "opportunityId": "O-200", "status": "Approved", "paymentStatus": "Paid"}],
	"orders": []
}
```

`salesforce_record_lookup` returns only trusted record IDs, customer/account ID, owner ID, record status, association IDs, payment status, and the minimum fields needed to describe the proposed action. The server repeats decisive business checks during writes. Lead association requires both records to exist, identical customer/account IDs, identical lead and opportunity owner IDs, requester authorization, and no existing association. Quote conversion requires an eligible quote, matching quote/opportunity customer IDs, and payment status exactly `Paid`; missing, stale, or any other status blocks the write. Stable record IDs and idempotency/correlation keys prevent duplicate associations or orders after retries. Reset fixture copies between evaluations and label all results as mock/demo data.

Opportunity-owner changes have no MCP write tool. If needed, the workflow may perform an authorized minimal lookup, then stops ordinary action processing and submits a manager escalation through `create_manager_escalation`.

### Employee directory and transaction authorization

The synthetic employee directory fixture is [employees.sample.json](samples/employees.sample.json). Its schema includes `employeeId`, `name`, `department`, `role`, `managerId`, and `active`; all records are fictitious and contain no password field. Every new session first presents masked employee-ID and password fields. The application accepts only an active directory employee whose submitted password exactly equals the submitted employee ID; it validates this demo-only rule locally, outside chat and MCP calls, then immediately discards both submitted values. The session receives only a trusted employee subject and directory-derived department/role. Unknown ID, inactive employee, and password mismatch return the same generic denial. A user or agent cannot choose the authenticated employee ID, department, or role in chat or tool arguments. This weak credential rule is prohibited in production and must be replaced by enterprise SSO.

The deterministic application gate and each MCP server enforce this allowlist using the trusted department resolved from the employee record:

| Employee department | Allowed MCP transaction server(s) |
|---|---|
| Finance | ERP only |
| HR | HRMS only |
| Sales | Salesforce only |
| CXO | Salesforce, ERP, and HRMS |

Missing, inactive, malformed, or unmapped principals are denied. Other departments have no transaction-server access unless a future approved policy explicitly maps them. CXO access spans all three servers but does not bypass business validations, resource scope, confirmation, audit, or the user-visible PII masker. Names and employee IDs must be masked in all user-facing summaries and tool results.
Operation role checks are narrower than server scope: Finance Manager may open/close periods; Finance Analyst and Finance Manager may generate the implemented balance sheet; HR Specialist and HR Manager may change a reporting manager; Sales Representative and Sales Manager may associate leads or convert eligible paid quotes. Any CXO role may use those listed business workflows. Additional read-only Finance/HR/Sales operations described in the books remain guidance-only until implemented as separate allowlisted tools.

### ERP MCP demo setup

The ERP FastMCP server is separately configured and allowlisted, and reads/writes only an isolated copy of [erp.sample.json](samples/erp.sample.json). It exposes `erp_reporting_period` and `erp_generate_balance_sheet`; it does not expose arbitrary ledger mutation or a live ERP API. The period tool independently permits only the Finance Manager role or any CXO role; a Finance Analyst is denied even though Finance employees otherwise have ERP server scope. It opens a period only when its state is `not_open` and its prior period is closed; it closes only an open period whose reconciliation and approval checklist is complete. Both transitions require an immediately preceding user confirmation and are idempotent. Balance-sheet generation remains available to all Finance roles and CXO roles; it requires a closed period, calculates totals from fixture accounts, and publishes only when total assets equal total liabilities plus equity. Invalid state, incomplete close evidence, or unbalanced totals produce no write/report. Return mock/demo status and a minimized report reference; pass all text through PII masking.

### HRMS MCP demo setup

The HRMS FastMCP server is separately configured and allowlisted, and reads/writes only an isolated copy of [hrms.sample.json](samples/hrms.sample.json). Its `hrms_change_employee_manager` tool accepts employee and proposed manager references from the validated plan but receives the trusted requester context from the application, not from model-authored identity claims. It verifies the requester is HR or CXO, both target employees exist and are active, the new manager is not the employee, and walking the manager chain would not create a cycle. Require immediate confirmation of a PII-masked change summary, then mutate only the isolated fixture copy. Use an idempotency key and return a masked mock/demo result. No live HRMS API or broader employee-record read is available.

## Common execution contract

Each adapter has a typed input/output schema, explicit required/optional fields, size limits, enum validation, timeout, normalized error categories, and correlation/idempotency support where relevant. In the prototype, idempotency is achieved by checking record state (a repeated association or conversion returns "already associated" or the existing order) rather than with idempotency keys, and calls time out after 15 seconds without automatic retry. Reject unknown fields. Return only the minimum data required by the next step. Keep raw provider payloads inside the adapter and out of prompts/logs.

The execution sequence is: parse proposed call -> validate schema -> bind trusted requester context from the application -> check allowlist and policy -> check authorization/scope -> obtain user confirmation if consequential -> enforce per-turn budget -> execute under timeout/idempotency rules -> normalize result -> re-check output for sensitive content -> report status. No model response can skip a stage.

## Identity, authorization, and confirmation

- Identity context must come from a trusted authentication integration or an explicitly labeled synthetic test fixture, never from a name/email asserted in chat. For the demo, the masked per-session login described above is required; its credential values are never passed to MCP servers. Servers receive only trusted validated principal context and independently resolve/verify the department.
- In the prototype, resolve the authenticated demo employee from the shared employee fixture; derive department/role from that record and pass the validated principal through a trusted application-to-server context. The server revalidates it against the fixture. Never trust caller-provided department/role fields.
- Enforce transaction server scope in both application and server code: Finance -> ERP, HR -> HRMS, Sales -> Salesforce, CXO -> all three; deny all other/missing scopes. Apply operation-specific role checks as well: only Finance Managers and any CXO role may open/close ERP reporting periods; other Finance ERP tools remain available to Finance roles unless separately restricted.
- Validate user-to-resource ownership for status and read operations. Return a generic denial that does not reveal whether another user's resource exists.
- Check configured tool scope, user role, request purpose, and target environment on every call. Apply least privilege and separate admin configuration from employee actions.
- Ask for confirmation immediately before each consequential create/submit action, showing a sanitized summary and target. A changed target or summary requires renewed confirmation.
- Approval remains in the authoritative workflow; the copilot can initiate a request only.

## Failure behavior

Distinguish rejected, failed, timed out, and unknown outcome. For a possible accepted-but-timed-out create, query using the idempotency/correlation reference before retry. Use bounded retries only for explicitly retryable failures. A failed or unknown result never becomes a success claim. If escalation is unavailable, stop unsafe automation and show the configured fallback or state that no fallback is configured.

## Observability and testing

Record tool name, normalized outcome, latency, and correlation ID only. Do not log request/response bodies by default. Contract tests cover valid/invalid schemas, missing identity, unauthorized resource, absent confirmation, timeout, duplicate retry, malformed response, sensitive tool output, and mock-vs-system-of-record status claims.

## Requirement coverage

Primary: TOOL-01..17, FR-IAM-02..06, FR-SF-02..05, FR-ERP-01..02, FR-HRMS-01, FR-SN-01, FR-WD-02, FR-ESC-01..03, FR-ADM-02, PLN-01..03, EDGE-01..05, EDGE-10..18, EDGE-20..31.