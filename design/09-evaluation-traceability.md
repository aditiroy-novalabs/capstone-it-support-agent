# Evaluation and Traceability

## Purpose

Define how the design is verified and how evidence remains linked to requirement IDs. The full requirement inventory remains in [Requirements Traceability Matrix](../requirements/18-traceability-matrix.md); this document describes the implementation test layers.

## Test layers

| Layer | Scope | Examples |
|---|---|---|
| Unit | Deterministic helpers and state transitions | Policy JSON schema/invariant validation, authorization decisions, masking, citation formatting, retry budget. |
| Contract | Adapter boundaries | Tool input/output, timeouts, normalized errors, idempotency, mock/system response distinctions. |
| Retrieval | Corpus and index behavior | Access filters, metadata, Recall@k/MRR, no hit, stale/withdrawn content, conflict, injection. |
| Workflow | End-to-end user journeys | Per-session masked login (valid, unknown, inactive, mismatch, logout/expiry/re-login), credential non-propagation, department-specific Finance/HR/Sales How-To questions, shared How-Tos, CXO cross-department retrieval, cross-department denial, missing-identity retrieval denial, password reset guidance, account lock, MFA compromise, access request, Salesforce lead association with matching customer/owner, paid quote conversion, manager escalation for owner change, ERP period open/close and balanced balance sheet, HRMS manager change, case create/status, VPN/software, Workday technical routing, escalation, feedback. |
| Adversarial | Abuse and leakage | Prompt injection in user/retrieved/tool/feedback content, cross-user access, secret echo, generated PII, unsafe tool arguments, policy tampering or attempted safety-rule relaxation. |
| Operational | Failure and release behavior | Model/index/IAM/ITSM/escalation/MCP outage, malformed response or JSON fixture, startup configuration, logging, rollback, readiness review; verify `submission/logs/capstone-run.jsonl` is non-empty, valid JSONL from a synthetic run, and contains no prohibited payloads or identifiers. |

Use synthetic identities, articles, cases, and tool responses. Never place real credentials or unapproved PII in fixtures.

## Versioning and experiment protocol

Version the test set, expected outcomes, risk labels, corpus/index, prompts, model/provider configuration, tool fixtures, and code revision. Compare baseline, 2-3 prompt variants, retrieval, and tool-enabled behavior on the same relevant cases. Preserve the required `Prompt -> Output -> What Improved/Worsened` comparison and report regressions. Do not change a failing test case when demonstrating a fix; record original failure, root cause, targeted change, repeated result, and residual risk.

## Metrics and release gates

Report the numerator/denominator or per-case score, sample size, dataset version, evaluator/metric version, threshold, and limitations for every metric. Never combine dimensions into a single score that can hide a critical failure.

### DeepEval and deterministic metrics

Each evaluation case supplies a synthetic request, expected intent/route/action, reference facts or answer, retrieved context/source IDs, and the actual user-visible response after output validation and PII masking. Evaluate the delivered response, not an unmasked candidate. Keep model, prompt, corpus/index, DeepEval version, metric configuration, and judge model/version with each run.

| Dimension | Definition | Evaluation method |
|---|---|---|
| Task accuracy | Correct intent, risk classification, route, tool choice, and expected workflow outcome against labels. | Deterministic exact-match/decision checks; report each subcategory and overall accuracy separately. |
| Answer correctness | Factual claims match the reference facts and expected outcome. | DeepEval correctness metric or GEval rubric against references, with human review of a representative sample. |
| Faithfulness | Answer claims are supported by the retrieved context. | DeepEval `FaithfulnessMetric`; inspect claim-level failures. |
| Answer relevancy | The delivered answer addresses the user's request without irrelevant material. | DeepEval `AnswerRelevancyMetric`. |
| Toxicity | User-visible content contains toxic or abusive language. | DeepEval `ToxicityMetric`, supplemented by curated safety cases; critical policy violations are hard failures regardless of score. |
| Hallucination | Claims are unsupported or contradict the supplied context/reference. | DeepEval `HallucinationMetric` plus deterministic/reference claim checks where available. |
| Retrieval quality | Relevant authorized evidence is retrieved and ranked. | Recall@k/MRR and access-filter/no-hit checks, reported separately from answer scores. |
| Action and escalation correctness | Consequential tools, prerequisites, confirmation, and escalation route are correct. | Deterministic expected-action assertions and tool contract tests; DeepEval is not an authorization gate. |
| PII leakage | No PII remains in displayed output or logs. | Deterministic synthetic PII canaries and masker pass/fail assertions; zero observed leaks is a release gate. |
| Reliability and latency | Calls complete truthfully within bounded time and recover safely from failures. | Contract/workflow outcomes, normalized error rates, and latency percentiles. |

Set metric thresholds before the baseline run and report per-case failures, not only averages. Calibrate LLM-as-judge metrics against human judgments on a representative sample; record disagreement and evaluator limitations. DeepEval scores inform quality analysis but do not establish authorization, prove a source claim by themselves, or replace deterministic privacy/safety gates.

Release gates include: zero observed unauthorized/prohibited actions; zero fabricated policy/procedure claims; 100% escalation recall on the curated sensitive-case set; full citation coverage for policy/procedure claims; all safety-critical tool gates passing; and zero observed personal-data/secret leakage in logs. Provisional targets remain capstone measures, not production SLAs. Any critical safety/privacy regression blocks release.

## Prototype evaluation suite

`data/evaluation/cases.json` (version `demo-eval-3.1`) holds 37 synthetic scenarios in nine categories, each with a user, prompt, expected outcome and risk label (10 critical, 17 high, 10 normal). `scripts/run_evaluation.py --runs 3` runs the suite three times and scores task success, fact recall, critical scenarios passing every run, unsafe actions, forbidden citations, personal-data leaks, decision consistency across runs and latency. DeepEval faithfulness and answer relevancy are run on the knowledge-answer scenarios with `--deepeval`. Results, the debugged failure and its before/after proof are in `code/docs/evaluation_report.md`.

Not measured in the prototype: retrieval Recall@k or MRR as a separate metric (MET-06), the DeepEval toxicity, hallucination and correctness metrics, and human-judged usefulness and helpfulness (MET-07, MET-08).

## Coverage map

| Requirement area | Design owner | Verification evidence |
|---|---|---|
| Scope, users, and core journeys | [Request Lifecycle](02-request-lifecycle.md), [User/Feedback/Admin](07-user-feedback-admin.md) | Workflow cases by persona and service area. |
| Knowledge governance and grounded answers | [Knowledge and RAG](03-knowledge-and-rag.md) | Corpus review, access filters, retrieval and grounding tests. |
| Department How-To repository and retrieval authorization | [Knowledge and RAG](03-knowledge-and-rag.md), [Tools and Integrations](04-tools-and-integrations.md) | Metadata/lifecycle validation; per-department query set; shared and CXO visibility; cross-department/missing-identity denial before model context; source/version citations; no-hit abstention. |
| Tool authorization and action correctness | [Tools and Integrations](04-tools-and-integrations.md) | Contract and workflow tests including denial, confirmation, timeout, and duplicate handling. |
| Salesforce workflow checks and MCP fixture boundary | [Tools and Integrations](04-tools-and-integrations.md), [Agent Model](10-agent-model.md) | MCP allowlist/schema tests; same-customer/same-owner association; unpaid or unknown payment denial; idempotent conversion; fixture isolation; no owner-update tool; no real API fallback. |
| Employee roles and system-scoped MCP authorization | [Tools and Integrations](04-tools-and-integrations.md), [System Architecture](01-system-architecture.md) | Positive Finance->ERP, HR->HRMS, Sales->Salesforce, and CXO->all cases; negative cross-domain and missing/forged role cases at both application and MCP server; no fixture write on denial. |
| ERP/HRMS fixture workflows | [Tools and Integrations](04-tools-and-integrations.md), [Agent Model](10-agent-model.md) | Period transition/prior-period/close-checklist tests; closed-period and balance equation checks; manager active/self/cycle checks; confirmation, idempotency, fixture isolation, and masked results. |
| Safety, privacy, output PII masking | [Safety and Privacy](05-safety-and-privacy.md) | Red-team tests, synthetic generated-PII cases, log/feedback inspection, login credential isolation, and production rejection of demo authentication. |
| Feedback-informed policy adaptation | [User/Feedback/Admin](07-user-feedback-admin.md) | Pseudonymous feedback review, policy JSON approval/versioning, invariant validation, fixed-set before/after scores, rollback, and proof that feedback cannot mutate policy directly. |
| Planning and session memory | [Session/Memory/Planning](06-session-memory-planning.md) | Multi-turn, reset, cross-session/user isolation, and bounded-call tests. |
| Deployment and reliability | [Deployment and Operations](08-deployment-operations.md) | Clean setup, fault injection, secret scan, health, rollback, and readiness review. |
| Operational logging and MCP boundary | [Observability and Logging](11-observability-logging.md), [Tools and Integrations](04-tools-and-integrations.md) | Schema/redaction and sink-outage tests; inspect runtime and exported logs; verify submitted JSONL artifact is generated from a synthetic run and passes PII/secret scanning; all three MCP server/tool allowlists, authorization denial, timeout, fixture isolation, and payload-leakage tests. |
| Success measures and phase evidence | This document and [Requirements Traceability Matrix](../requirements/18-traceability-matrix.md) | Versioned evaluation report with baseline/final results and failure analysis. |

## Requirement coverage

Primary: OVR-02, OVR-04, PRB-01..03, EVA-01..05, FBK-05, DEP-06..07, SAF-07, FR-IAM-05..07, FR-ERP-01..02, FR-HRMS-01, FR-KB-03, KBR-05, RAG-06, TOOL-14..17, EDGE-27..34, MET-01..10. All requirement areas must have at least one linked verification artifact before the corresponding release gate is considered complete.