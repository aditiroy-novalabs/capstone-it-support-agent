# Enterprise IT Support Copilot Requirements

This folder contains modular requirement artefacts for the Industry Capstone Scenario 3 implementation: **Enterprise IT Support Copilot**. These files are deliberately separate; together they describe product intent, cross-functional scope, behaviors, controls, evaluation, and deployment readiness without forming a single BRD.

## Artefacts

1. [Project Overview](01-project-overview.md)
2. [Business Problem Statement](02-business-problem.md)
3. [User Personas](03-user-personas.md)
4. [Scope Definition](04-scope-definition.md)
5. [Functional Requirements](05-functional-requirements.md)
6. [Non-Functional Requirements](06-non-functional-requirements.md)
7. [Knowledge Base Requirements](07-knowledge-base-requirements.md)
8. [RAG Requirements](08-rag-requirements.md)
9. [Tool Requirements](09-tool-requirements.md)
10. [Planning Requirements](10-planning-requirements.md)
11. [Memory Requirements](11-memory-requirements.md)
12. [Safety Requirements](12-safety-requirements.md)
13. [Feedback and RLHF Requirements](13-feedback-adaptation.md)
14. [Evaluation Requirements](14-evaluation-requirements.md)
15. [Deployment Requirements](15-deployment-requirements.md)
16. [Risks and Edge Cases](16-risks-edge-cases.md)
17. [Success Metrics](17-success-metrics.md)
18. [Requirement Traceability Matrix](18-traceability-matrix.md)

## Conventions and assumptions

- Requirement IDs are stable identifiers. Do not reuse a retired ID; mark it deprecated and issue a new one.
- Priority uses **Must**, **Should**, or **Could**. Must requirements are release gates for the relevant phase; Should and Could items are sequenced by risk and capstone time.
- Acceptance criteria are intended to be verifiable by a test, review, or recorded demonstration.
- The course source is `Week 21 Capstone Project.pdf`, Scenario 3. It requires refusal of unsafe or policy-violating requests, no fabricated policies, escalation of sensitive or unresolved cases, and no personal data in logs. It also requires evidence through nine phases, prompt comparison on the same test set (2–3 variants), and at least one failure analysis with a fix.
- The existing blueprint describes a Streamlit UI, Python/LangChain orchestration, local FAISS retrieval, DeepEval evaluation, three FastMCP transaction servers, and no external database. The demo uses synthetic employee and system fixtures with Finance->ERP, HR->HRMS, Sales->Salesforce, and CXO->all-system scope. These are prototype constraints, not approval for production deployment; provider, tenant, data residency, and enterprise integration approvals remain deployment decisions.
- All integrations described here are contracts to be validated with the organization. The capstone must use mocks or sandbox systems unless authorized production access is explicitly granted.

## Prototype scope

The capstone prototype implements the core of these requirements: authenticated sessions, department-scoped retrieval with citations, the Salesforce, ERP and HRMS transactions through MCP, multi-step plans, short-term memory, escalation, feedback-driven policy adaptation, metadata-only logging and the evaluation suite. The following are **deferred** (not implemented) or **partly met**. Account, ServiceNow, Workday, VPN and software topics are answered as guidance from the IT knowledge book only.

| Requirement | Status in the prototype |
|---|---|
| FR-IAM-02, TOOL-02, TOOL-03 | Deferred: no account-state lookup or account-recovery tool |
| FR-IAM-04, TOOL-04 | Deferred: no access-request submission |
| FR-SN-01, TOOL-05 | Deferred: no ServiceNow case creation or status |
| FR-SF-02, TOOL-06; FR-WD-02, TOOL-07; FR-END-01, TOOL-08; FR-END-02, TOOL-09 | Deferred: guidance only |
| TOOL-11, TOOL-14 | Partly met: not separate tools; the write tools and sign-in perform the record and directory checks |
| TOOL-10 | Met with two tools: `create_support_escalation` and `create_manager_escalation` |
| FR-ADM-02 | Partly met: policy changes require the `policy_admin` role and keep a change record, but the role is a command-line argument, not a verified identity; there is no admin interface |
| FR-FB-01 | Partly met: rating and reason are collected; free-text comments are deliberately not collected, and feedback is not linked to the interaction ID |
| FR-FB-02 | Partly met: unsafe and privacy reports are stored for review but do not show the escalation route |
| RAG-03, KBR-02, FR-KB-02 | Partly met: no-evidence and low-relevance cases abstain; source conflict, precedence and expiry beyond an active flag are not implemented |
| RAG-04, MET-06 | Partly met: answer quality and faithfulness are measured; retrieval Recall@k or MRR is not measured separately |
| MET-07, MET-08 | Not measured: no human-judged usefulness or helpfulness ratings |
| PLN-03, TOOL control requirements | Partly met: step, retry and time limits exist but are fixed in code, not configurable; idempotency uses record-state checks instead of keys |

## Source

`Week 21 Capstone Project.pdf`, Industry Capstone, Scenario 3 and Phases 1–9; `MULTI_AGENT_BLUEPRINT-2.md`, current prototype stack notes.