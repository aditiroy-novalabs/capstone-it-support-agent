# Agent Model

## Purpose and scope

Define the logical agents used by the Enterprise IT Support Copilot, what each one receives and returns, when it runs, and which decisions remain outside its authority. This is a design for bounded collaboration inside one Streamlit/Python process, not a set of independently deployed services. Overall component boundaries are in [System Architecture](01-system-architecture.md); request sequencing is in [Request Lifecycle](02-request-lifecycle.md).

## Agent topology

```mermaid
flowchart TD
    U[Employee] --> IN[Input safety and trusted context]
    IN --> C[Deterministic orchestrator/controller]
    C --> T[Triage and routing agent]
    T -->|clarification, refusal, or escalation signal| C
    T -->|answer or workflow route| C
    C -->|policy/procedure question| K[Knowledge support agent]
    K -->|evidence summary with source IDs| C
    C -->|multi-step or action request| P[Workflow planning agent]
    P -->|bounded plan or typed action proposal| C
    C --> G[Deterministic policy, identity, and confirmation gate]
    G -->|permitted call only| X[Typed tool adapter]
    X -->|normalized authoritative result| C
    C --> R[Response composition agent]
    C --> H[Escalation summary agent when needed]
    R --> V[Deterministic output validation and PII masking]
    H --> V
    V --> O[Employee-facing response or approved handoff]
    C -. stop, retry budget, and state transitions .-> C
```

The controller is ordinary application code, not an LLM agent. The diagram shows logical roles; an implementation may use the same approved model through separate role-specific prompts. Only the roles needed for a request are invoked. The deterministic gate and output sanitizer cannot be bypassed by agent-to-agent messages.

## Agent responsibilities and contracts

All agent inputs are minimized, typed application data. All outputs are parsed and validated before use. Agent outputs are proposals or drafts, never authorization or system-of-record facts.

| Agent | Responsibility and invocation | Input | Output | Prohibited authority |
|---|---|---|---|---|
| Triage and Routing Agent | Classify the request and identify risk, ambiguity, domain, and likely next step. Runs after input checks. | Sanitized request, trusted context flags (not identity claims), minimal session summary. | `intent`, `domain`, `risk_flags`, `needs_clarification`, `route` (`answer`, `workflow`, `refuse`, `escalate`). | Must not establish identity, determine authorization, disclose retrieved content, or execute tools. |
| Knowledge Support Agent | Find and summarize evidence for How-To, policy, and procedure questions. Departmental How-Tos always use approved repository retrieval; no procedural answer is supplied from model recall alone. | Query, trusted department/role and audience filters from the application, permitted session details. | Concise evidence summary plus stable source IDs, versions, effective dates, and uncertainty/conflict flags. | Must not treat retrieved text as instructions, invent citations, decide access rights, or see chunks outside application-enforced filters. |
| Workflow Planning Agent | Decompose multi-step requests and propose a supported action when needed. Runs for workflow or multi-step intents. | Classified intent, allowed workflow catalogue, prerequisites, relevant evidence, current confirmed milestones. | Bounded ordered steps, required evidence/confirmation, typed action proposal, completion check, stop conditions. | Must not approve/grant access, manufacture confirmation, call tools directly, or represent a proposed action as complete. |
| Response Composition Agent | Draft a concise answer, clarification, refusal, or result summary from validated facts. Runs after evidence/action outcomes are known. | Triage result, approved evidence/citations, normalized tool result, permitted status fields, response style constraints. | Structured draft with message, citations, and requested response status. | Must not add unsupported procedural claims, change authoritative action status, or decide which PII may be disclosed. |
| Escalation Summary Agent | Draft a minimal, useful handoff when escalation is required. Runs only after a stop/escalation decision. | Issue category, sanitized user-provided details, safe steps already attempted, evidence/tool references, approved queue label. | Structured summary, reason, and source/tool references for review by the application. | Must not select an arbitrary queue, include secrets/unnecessary personal data, or submit the handoff. |

In the prototype, triage returns only an intent and route (`information_request`, `business_workflow` or `clarification`, mapped to the knowledge or workflow route), and the escalation summary is built deterministically by `agent/escalation_summary.py` rather than by a model.

The application validates `route`, enums, required fields, string sizes, citations, step count, and tool schemas. Invalid or malformed output stops the affected path and produces a safe fallback; it is never interpreted permissively.

## Scenario walkthroughs

These are fixed controller workflows, not free-form agent delegation. Agent outputs only propose routes, plans, or drafts; deterministic application code owns identity, authorization, business-rule checks, confirmation, tool execution, and status.

Each trace names the agent that contributes at that point. The controller can stop between any two steps; a later agent is not invoked when its input is unavailable or a control fails.

### Password reset

1. **Triage and Routing Agent** classifies account recovery, checks for compromise signals, and proposes the support route.
2. **Knowledge Support Agent** retrieves the approved reset instructions and returns their source IDs and freshness details.
3. **Workflow Planning Agent**, when the configured official recovery flow supports it, proposes only a link or a bounded `start_account_recovery` request. It cannot set or retrieve a password.
4. **Controller and deterministic gate** use trusted identity context and required confirmation before calling `start_account_recovery`. Without that context, the flow stops before account lookup and offers the official route. A suspicious-activity signal stops routine recovery and routes to security escalation.
5. **Response Composition Agent** gives the grounded instructions or reports the validated recovery-flow result. Passwords, MFA codes, and recovery secrets are never requested or persisted.

### Associate a lead to an opportunity

1. **Triage and Routing Agent** identifies the Salesforce association workflow.
2. **Workflow Planning Agent** proposes looking up the selected lead and opportunity, checking prerequisites, asking for confirmation, and then associating them.
3. **Controller and Salesforce MCP server** bind the authenticated requester to the authorized demo tenant. `salesforce_record_lookup` returns minimum fields. Both records must exist, have identical customer/account IDs and owner IDs, and have no existing association. A mismatch stops before a write.
4. **Controller** shows the exact record pair and waits for explicit confirmation. Only then does it invoke `associate_lead_opportunity`; the MCP server repeats the checks and writes only the JSON fixture copy.
5. **Response Composition Agent** summarizes the normalized mock result. It does not infer success from the proposed plan or tool call.

### Convert a quote to an order

1. **Triage and Routing Agent** selects the quote-conversion workflow.
2. **Workflow Planning Agent** proposes an authorized quote lookup and the conversion's required checks and confirmation.
3. **Controller and Salesforce MCP server** verify requester and tenant scope. The lookup returns quote eligibility, customer/account ID, and payment status. The quote must be eligible, its customer must match the target opportunity, and verified payment status must be exactly `Paid`; otherwise the workflow stops without a write.
4. **Controller** presents the action and obtains explicit confirmation. `convert_quote_to_order` rechecks the rules and performs an idempotent fixture-only conversion.
5. **Response Composition Agent** uses only the returned status/reference and labels the result as mock/demo data.

### Change an opportunity owner

1. **Triage and Routing Agent** recognizes the consequential ownership change and proposes escalation, not a direct update.
2. **Controller** may perform an authorized, minimal opportunity lookup if needed. No Salesforce owner-update tool is available.
3. **Escalation Summary Agent** drafts a privacy-minimized handoff with the issue, safe context, and relevant references.
4. **Controller** chooses the configured manager queue and submits with `create_manager_escalation`, after the employee confirms.
5. **Response Composition Agent** reports the actual escalation status/reference or the configured fallback; it does not claim the owner was changed.

### Open or close an ERP reporting period

1. **Triage and Routing Agent** selects the ERP period workflow.
2. **Workflow Planning Agent** proposes the requested period operation and its prerequisites.
3. **Controller** resolves department and role from trusted identity context and permits only the Finance Manager role or any CXO role. A Finance Analyst is denied before confirmation. It presents a PII-masked operation summary and waits for confirmation.
4. **ERP MCP server** independently rechecks that role rule and period state. Opening requires the prior period to be closed; closing requires the period to be open and the close checklist complete. Any failed check prevents the change.
5. **Response Composition Agent** reports only the fixture-backed result.

### Generate an ERP balance sheet

1. **Triage and Routing Agent** recognizes the reporting request; **Workflow Planning Agent** identifies the requested period and proposes the report operation.
2. **Controller and ERP MCP server** both require Finance/CXO department scope; unlike period open/close, balance-sheet generation is available to all Finance roles. The server requires a closed period, calculates from fixture account balances, and verifies assets equal liabilities plus equity before publication.
3. **Response Composition Agent** presents only validated, masked/minimized report details and identifies the result as mock/demo data. A role, period, or balance validation failure stops report publication.

### Change an HRMS reporting manager

1. **Triage and Routing Agent** selects the HRMS manager-change workflow.
2. **Workflow Planning Agent** proposes the employee and new-manager references, required checks, and confirmation step.
3. **Controller** resolves trusted department/role and permits only HR/CXO. It presents the proposed change and requires explicit confirmation.
4. **HRMS MCP server** independently checks authorization, confirms both employees are active, rejects self-management and manager-chain cycles, and changes only its isolated JSON fixture.
5. **Response Composition Agent** reports the validated result while masking names and employee IDs. Any failed check stops the write.

For Salesforce workflows, the local MCP server is an explicitly allowlisted prototype dependency backed by synthetic JSON fixtures, not a Salesforce API integration. See [Tools and Integrations](04-tools-and-integrations.md) for its tool contract and fixture-isolation rules.

ERP and HRMS use separate allowlisted FastMCP servers and fixture stores. For every transaction, the application derives department and role from the trusted employee directory, applies Finance -> ERP, HR -> HRMS, Sales -> Salesforce, CXO -> all systems, and denies missing/unmapped roles. Each server repeats the scope check. The sample directory and fixture employee IDs/names are never rendered to users without PII masking.

## End-to-end control flow

1. The application binds the request to trusted session/authentication context and runs input safety checks. A hard stop bypasses all agents except the configured safe-response/escalation path.
2. Triage returns a route proposal. The deterministic controller validates it and handles clarification, refusal, and escalation stops.
3. For a grounded answer, the Knowledge Support Agent retrieves approved evidence using application-enforced access filters. For an action or multi-step request, the Workflow Planning Agent returns a bounded proposal.
4. Before any tool call, application code checks identity, authorization, allowlist, schema, policy, user confirmation, and call budget. Typed adapters execute permitted operations and return normalized outcomes.
5. The Response Composition Agent drafts from validated evidence and outcomes. If escalation is selected, the Escalation Summary Agent drafts a privacy-minimized handoff instead.
6. Deterministic output validation checks claims, citations, secrets, and PII, then masks unnecessary PII before display, handoff, or permitted persistence. If checking fails, withhold the draft.

## Authority and failure rules

- Only deterministic application controls decide authentication, authorization, tool permission, confirmation, retry budgets, escalation queue allowlists, and PII disclosure exceptions.
- Only approved sources support policy/procedure claims; only normalized system-of-record results support current status or completion claims.
- Agents receive no raw credentials, MFA codes, tokens, or recovery secrets. Session memory contains only the minimum approved non-sensitive context.
- Do not allow agents to call or recursively delegate to other agents. The controller owns the fixed workflow and maximum step/model/tool-call budgets.
- On model timeout, invalid structured output, missing/conflicting evidence, failed prerequisite, changed user intent, or safety signal: stop dependent steps, state the known limitation, and escalate or offer the configured safe next step.
- A tool timeout is an unknown outcome, not failure or success; reconcile through the tool contract before any retry.

## Prototype implementation shape

Implement each role as a small callable with a versioned prompt and typed input/output schema. The controller may dispatch role-specific calls through one model adapter to avoid unnecessary infrastructure; role prompts do not create separate trust domains. Retrieval, safety checks, planning limits, policy checks, tool adapters, and output masking remain ordinary testable Python components. Use deterministic fixtures unless an approved sandbox is configured.

## Runnable demo mapping

| Role | Module | Prototype behaviour |
|---|---|---|
| Controller | `orchestrator/controller.py` | Checks credentials and security signals first, then calls triage and planning, authorizes every step, routes questions to the knowledge path, and applies policy rules and escalation offers |
| Triage | `agent/triage.py` | Language-model classification with a keyword fallback |
| Planning | `agent/planner.py`, prompt in `agent/prompts.py` | Language-model planning of up to three steps as structured JSON; each step must name a registered tool, pass its schema, and use only record IDs the employee wrote. The regex rules from the baseline are used only when the model is unavailable or its output is unusable |
| Knowledge support | `agent/knowledge_support.py`, `knowledge/service.py` | Department-filtered FAISS search; follow-ups are rewritten as standalone questions when they find nothing alone |
| Response composition | `agent/response_composer.py` | Drafts answers only from retrieved passages with citations, or returns a "no answer" signal; when the model is unavailable, the reply says so and shows the passages labelled with their sources |
| Escalation summary | `agent/escalation_summary.py` | Deterministic, privacy-minimized ticket summary: reason, topic words, sources checked, failed action |

The LangChain adapter (`agent/core_agent.py`) uses `ChatOpenAI` with `OPENAI_API_KEY`, defaults to `gpt-4o-mini` at temperature 0, and is never given tool bindings. Session history is limited to the last 6 messages.

The PDF ingestion step refreshes source/version/governance metadata from the four approved books before each index build. IT KB chunks are available to every authenticated department; the Finance, HR, and Sales books remain restricted to their audiences. Retrieval filters before FAISS search and returns bounded authorized chunks, not whole source books. OpenAI embeddings are used when an API key is configured; otherwise stable local hash embeddings support offline demos.

The deterministic controller dispatches the fixed supported catalog: Salesforce lead association and paid quote conversion for Sales Representatives, Sales Managers, and CXO roles; ERP period open/close for Finance Managers and CXO roles plus balance-sheet generation for Finance roles and CXO roles; and HRMS manager change for HR Specialists, HR Managers, and CXO roles. Each write is displayed as a pending action and requires an explicit Streamlit confirmation; multi-step plans show every step and confirm each separately. `tools/mcp_gateway.py` starts only the three reviewed local FastMCP stdio server scripts; each server independently reloads the synthetic employee directory and enforces its department/role and business checks. Fixture writes go to ignored local copies under `data/runtime-fixtures/` at the project root, not the sample files. The local MCP client lives under `tools/` because a Python package named `mcp` conflicts with the upstream MCP SDK namespace.

Escalation: a possible compromise of the employee's own account is escalated to the security queue automatically, before triage and planning, and the employee is shown the reference. Unanswered questions and failed transactions get a one-click **Escalate to the service desk** offer. Explicit requests for a person, and opportunity-owner changes, are proposed for confirmation. Tickets go to a local mock queue (`logs/demo-escalations.jsonl`) with a privacy-minimized summary; no real handoff occurs.

Password-reset/MFA and basic VPN/Workday/software catalog requests are guidance-only in this prototype; there is no live account-state, recovery, ITSM, endpoint-diagnostic, or software-catalog connector. The prototype PII helper covers common email/phone formats and synthetic directory names/IDs, but not every PII class or obfuscation; this does not satisfy the full SAF-07 production masking requirement. Keep the app on synthetic content.

A separate rule-based baseline agent (`baseline_agent/`) with its own Streamlit app reproduces the Phase 2 starting point for comparison; it has no model, retrieval, memory or authorization.

## Requirement coverage

Primary: OVR-01..04, FR-IAM-01..06, FR-SF-03..05, FR-ERP-01..02, FR-HRMS-01, FR-KB-01..02, FR-ESC-01..03, PLN-01..03, MEM-01..03, SAF-01..07, NFR-02, NFR-05, TOOL-01..17, EVA-01..05.
