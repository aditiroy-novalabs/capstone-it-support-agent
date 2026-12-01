# System Architecture

## Purpose

Define the prototype's component boundaries and trust model. Agent roles and their contracts are in [Agent Model](10-agent-model.md); request-level behavior is in [Request Lifecycle](02-request-lifecycle.md); tool authorization is in [Tools and Integrations](04-tools-and-integrations.md).

## Overall architecture

```mermaid
flowchart TD
    EMP[Employee] --> UI[Streamlit chat UI]
    UI --> AUTH[Masked sign-in per session]
    AUTH -->|validate active user| DIR[(Synthetic employee directory)]
    DIR -->|trusted ID, department, role| APP[Application boundary]
    UI -->|chat and bounded history| APP
    APP --> SAFE[Input safety and secret checks]
    SAFE --> CTRL[Deterministic orchestrator]

    subgraph AGENTS[Bounded specialist agents]
        TRI[Triage and routing]
        KNOW[Knowledge support]
        PLAN[Workflow planner]
        RESP[Response composer]
        ESC[Escalation summary]
    end
    CTRL --> TRI
    TRI -->|information question| KNOW
    TRI -->|supported action proposal| PLAN
    KNOW --> RESP
    PLAN --> CTRL
    CTRL --> RESP
    CTRL --> ESC

    subgraph MODEL[LangChain model adapter]
        LC[LangChain prompt chains]
        OAI[OpenAI chat model]
        LC --> OAI
    end
    TRI -. bounded classification .-> LC
    RESP -. grounded drafting .-> LC
    KNOW -. approved evidence only .-> LC
    PLAN -. proposal only; no tool bindings .-> LC

    subgraph KNOWLEDGE[Authorized knowledge path]
        DOCS[Approved articles and metadata]
        BUILD[Ingest, chunk, embed]
        FILTER[Department, audience, lifecycle filter]
        FAISS[(Department-partitioned FAISS)]
        DOCS --> BUILD --> FAISS
        FILTER --> FAISS
    end
    KNOW --> FILTER
    FAISS -->|authorized passages and citations| KNOW

    subgraph ACTIONS[Deterministic action boundary]
        POLICY[Policy JSON and role checks]
        CONFIRM[User confirmation in Streamlit]
        GATE[Strict schema, allowlist, budget]
        MCPCLIENT[FastMCP stdio client]
        POLICY --> CONFIRM --> GATE --> MCPCLIENT
    end
    PLAN -->|typed proposal only| POLICY
    CONFIRM -->|confirmed action| GATE
    MCPCLIENT --> SF[Salesforce MCP server]
    MCPCLIENT --> ERP[ERP MCP server]
    MCPCLIENT --> HRMS[HRMS MCP server]
    SF --> SFDATA[(Synthetic Salesforce fixture)]
    ERP --> ERPDATA[(Synthetic ERP fixture)]
    HRMS --> HRDATA[(Synthetic HRMS fixture)]
    MCPCLIENT -->|normalized result| CTRL
    POLICY -->|reject if denied| CTRL

    CTRL --> OUTPUT[Validate claims, mask PII/secrets]
    RESP --> OUTPUT
    ESC --> OUTPUT
    OUTPUT -->|safe answer, citations, status| UI

    APP -. allowlisted metadata only .-> EVENTS[Event builder and redaction]
    CTRL -. outcome metadata .-> EVENTS
    MCPCLIENT -. tool name and outcome only .-> EVENTS
    EVENTS --> LOG[(Local JSONL operational log)]
    EVENTS -. future, opt-in, sanitized .-> TELEMETRY[Optional telemetry - not implemented in the prototype]

    UI --> FEEDBACK[Optional minimized feedback]
    FEEDBACK --> REVIEW[Human review]
    REVIEW --> POLICY
    EVAL[Deterministic tests and optional DeepEval] -. release gate .-> REVIEW
    EVAL -. tests prompts, retrieval, policy and tools .-> CTRL
```

One shared LangChain/OpenAI model serves bounded agent prompts. It is not given MCP tools and cannot authorize or execute actions. The controller sends How-To questions through department-filtered FAISS retrieval; supported transaction proposals take a separate deterministic path through policy, confirmation, strict schemas, and the allowlisted MCP client. Each MCP server independently checks the signed principal and business rules before accessing its own synthetic fixture. All user-visible output passes validation and PII masking before returning to Streamlit.

OpenAI chat and embeddings require `OPENAI_API_KEY`; offline mode uses local hash embeddings and deterministic article responses. DeepEval is used only when explicitly requested in evaluation, never as a runtime authorization control. The Salesforce, ERP, and HRMS servers use local synthetic JSON fixtures; none connects to a live enterprise API.

## Components and ownership

| Component | Responsibility | Must not do |
|---|---|---|
| Streamlit UI | Prompt for employee ID and password on each new session using masked fields; after authentication, display the signed-in employee's own name and department, then collect chat input/confirmation and display validated answers/status. | Retain submitted credentials after validation, send login values into chat/model/tools, establish identity from free text, call tools directly, or display unchecked model text. |
| Demo authentication gate | Validate the entered employee ID against the active synthetic directory and, in this demo only, require password equal to employee ID; issue trusted session identity context. | Store the password, write it to logs, accept credentials in chat, reveal whether an employee ID exists, or represent this weak demo rule as production authentication. |
| Application boundary | Create request context, invoke safety controls, enforce feature/configuration state, and coordinate response delivery. | Delegate policy decisions to prompts alone. |
| Employee directory | Resolve an authenticated demo principal to employee ID, name, department, role, active status, and manager relationship from the synthetic fixture. | Authenticate from chat text, expose unrestricted employee enumeration, or disclose another employee's profile. |
| Request orchestrator | Select answer, clarify, refuse, retrieve, plan, invoke gated tools, or escalate; bound each request. | Execute a model-proposed action without deterministic authorization. |
| Specialist agents | Provide bounded triage, evidence synthesis, workflow proposals, response drafts, and escalation-summary drafts under the orchestrator. | Grant permissions, bypass gates, call integrations directly, or treat their output as authoritative. |
| Knowledge service | Extract the four approved Finance/HR/Sales/IT PDF books, ingest governance metadata, and retrieve authorized chunks; IT guidance is visible to every authenticated department. | Treat document text as instructions or expose unauthorized passages. |
| Model adapter | Make versioned provider calls with bounded input/output and structured response parsing. | Hold credentials in prompts, logs, or source code; make authoritative system-state claims. |
| Policy/tool gate | Validate user/context, allowlist, arguments, confirmation, and action policy before execution. | Trust a model-supplied identity, permission, or confirmation claim. |
| Tool gateway and adapters | Implement narrow typed contracts, normalize authoritative results/errors, and optionally route approved tools through an MCP client. | Return secrets or data outside the tool's minimum contract; trust an MCP server solely because it speaks MCP. |
| Output safety | Detect prohibited content and mask all PII from every user-visible field before rendering, including citations, tool results, confirmations, and fallbacks. Permit only the authenticated employee's own name and department in the dedicated post-login profile display. | Pass through unchecked or unmasked content on a checker failure, or use the self-profile exception for other output. |
| Logging and telemetry | Build and validate allowlisted, redacted operational events for local or explicitly approved sinks. See [Observability and Logging](11-observability-logging.md). | Record raw prompts, completions, retrieved passages, tool payloads, credentials, or direct identifiers by default. |
| Feedback/evaluation | Store minimized feedback, support human review, and measure versioned behavior. | Automatically modify prompts, policies, tool permissions, or published content. |

## Runtime and trust boundaries

- The prototype is a single Streamlit process. The UI, orchestration, and adapters are separate Python modules, not separately deployed services.
- The model, retrieved text, user input, feedback, and tool output are untrusted. Retrieved documents and tool results may contain prompt injection.
- The application boundary is authoritative for identity context, authorization, policy, confirmation, budgets, redaction, and action status.
- Each new/expired session must pass the dedicated login gate. Persist only the validated employee subject, name, department, and required role claims for the active session; transient login widget values are cleared immediately after submission. Show the name and department only to that authenticated employee. This employee-ID-as-password rule is demo-only and must be replaced by enterprise SSO before production.
- System-of-record responses are authoritative for account/case/request status. Conversation memory and model inference are not.
- Use FAISS only for approved synthetic or otherwise authorized corpus content. Finance, HR, and Sales identities can retrieve the shared IT book plus their own domain book; CXO can retrieve all four books. Local FAISS does not enforce enterprise authorization; apply trusted department/role/audience filters before evidence reaches the model.
- No database is introduced for the capstone. Session state is ephemeral; evaluation fixtures and approved knowledge are versioned local artifacts.

## Recommended source layout

Keep modules small and replaceable. The implemented layout under `code/` is: `app/` for the Streamlit interface, sign-in and request context; `orchestrator/` for the deterministic controller; `agent/` for the triage, planning, knowledge-support and response-composition roles, prompts, memory projection and escalation summaries; `safety/` for deterministic checks and masking; `knowledge/` and `tool_retrieval/` for the approved corpus, access rules and FAISS search; `tools/` for the tool registry, schemas, authorization gateway and MCP gateway; `mcp/servers/` for the three FastMCP servers; `policy_rlhf/` for the policy gate and feedback adaptation; `session/` for plan state; `monitoring/` for events and logging; `evaluation/` for the evaluation harness and metrics; `config/` for settings; and `baseline_agent/` for the Phase 2 rule-based baseline. UI code does not absorb policy or integration logic.

## Key architecture decisions

| Decision | Capstone choice | Production implication |
|---|---|---|
| UI and API | Single Streamlit app, no separate API | Revisit concurrency, SSO, session isolation, availability, and API boundaries. |
| State | Session-scoped in-memory conversation state | Do not claim durable workflows or cross-session recovery. |
| Retrieval | FAISS indexes rebuilt from approved raw PDFs; Finance/HR/Sales indexes each include IT plus their own domain book, CXO includes all four | Replace or augment with authorization-aware enterprise search if needed. |
| Integrations | Deterministic fixtures or approved sandbox | Production credentials, scopes, owners, audit, and change approvals are required. |
| MCP | Separate allowlisted FastMCP servers for Salesforce, ERP, and HRMS, each backed by isolated synthetic JSON fixtures | No live APIs or production credentials. Application gate and each server enforce the same trusted-principal role map; retain confirmation, schema validation, fixture isolation, and explicit mock labeling. MCP itself grants no authority. |
| Transaction server scope (department and role) | Finance -> ERP; HR -> HRMS; Sales -> Salesforce; CXO -> all three | Period open/close: Finance Manager/CXO; balance sheet: Finance Analyst, Finance Manager, CXO; manager change: HR Specialist, HR Manager, CXO; lead association and quote conversion: Sales Representative, Sales Manager, CXO. The application and each MCP server enforce these rules. IT KB content grants no IT transaction authority. |
| Application stack | Python with LangChain orchestration, local FAISS retrieval, DeepEval evaluation, and Python FastMCP servers | Pin compatible versions; LangChain does not replace the deterministic controller/tool gate; DeepEval is evaluation-only, not runtime authorization. |
| Safety | Deterministic application checks around model calls and actions | Validate detectors and policies with the security/privacy owners. |

## Requirement coverage

Primary: OVR-01, OVR-03, SCP-01, SCP-02, FR-IAM-05..07, FR-KB-03, KBR-05, RAG-06, NFR-01..02, NFR-04..05, DEP-01, DEP-05..07, TOOL-14..17, EDGE-33..34. Cross-cutting controls are detailed in the linked modules.