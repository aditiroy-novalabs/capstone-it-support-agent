# Solution Design

This folder describes the proposed solution for the Enterprise IT Support Copilot. Each document owns one design concern so it can be reviewed and revised independently. The requirements remain the source of truth; this design explains how to satisfy them.

## Documents

1. [System Architecture](01-system-architecture.md) - components, boundaries, and deployment shape.
2. [Request Lifecycle](02-request-lifecycle.md) - conversation flow, orchestration, response contract, and stop conditions.
3. [Knowledge and RAG](03-knowledge-and-rag.md) - source governance, ingestion, retrieval, grounding, and citations.
4. [Tools and Integrations](04-tools-and-integrations.md) - tool contracts, deterministic authorization, mocks, and failure behavior.
5. [Safety and Privacy](05-safety-and-privacy.md) - safety gates, PII masking, privacy boundaries, and logging controls.
6. [Session, Memory, and Planning](06-session-memory-planning.md) - bounded plans and short-lived context.
7. [User, Feedback, and Admin Workflows](07-user-feedback-admin.md) - Streamlit interactions, feedback review, and source/configuration governance.
8. [Deployment and Operations](08-deployment-operations.md) - prototype runtime, configuration, observability, and production decisions.
9. [Evaluation and Traceability](09-evaluation-traceability.md) - test strategy, requirement coverage, release gates, and evidence.
10. [Agent Model](10-agent-model.md) - agent roles, contracts, control flow, and authority boundaries.
11. [Observability and Logging](11-observability-logging.md) - structured operational events, privacy controls, sinks, and verification.

## Design principles

- Treat every model output as untrusted until deterministic application checks pass.
- Use approved, current evidence for policy and procedural claims; abstain when evidence is insufficient or conflicting.
- Keep authentication, authorization, confirmation, and tool execution outside the model.
- Restrict Finance to ERP transactions, HR to HRMS transactions, Sales to Salesforce transactions, and CXO to all three, with independent application and MCP-server enforcement.
- Use synthetic fixtures and sandbox integrations for the capstone. This design does not authorize production access.
- Keep personal data and secrets out of logs, long-term memory, feedback, and evaluation fixtures. Mask all PII in every user-visible field; withhold content if masking cannot be verified.
- Treat Must requirements and safety-critical metrics as release gates, not goals that can be averaged away.

## Scope and assumptions

The prototype follows the project blueprint: one Streamlit application, a Python orchestration layer, LangChain-compatible model/retrieval adapters, an approved OpenAI endpoint, local FAISS retrieval, DeepEval evaluation, and no external database or separate backend API. Salesforce, ERP, and HRMS transactions use separate allowlisted FastMCP servers backed only by synthetic JSON fixtures. Example fixtures are in [samples](samples/): [employee directory](samples/employees.sample.json), [Salesforce](samples/salesforce.sample.json), [ERP](samples/erp.sample.json), and [HRMS](samples/hrms.sample.json). Provider configuration and dependencies must be pinned and verified during implementation. No live Salesforce, ERP, or HRMS API is used by the prototype.

Production requires a separate architecture and approvals for enterprise SSO, authorization-aware search, approved model hosting, integration identity, durable workflow state, privacy/retention, availability, monitoring, and audit. The prototype's local FAISS index and Streamlit session state are not production security controls.

## Decision status

The documents state a recommended capstone design, not organization-specific policy. Items such as identity assurance, source precedence, queue ownership, retention periods, escalation hours, provider/tenant, and permitted PII disclosure require owner decisions before integration. Unresolved items are listed in the relevant module and must not be guessed by the agent.