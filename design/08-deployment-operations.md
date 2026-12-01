# Deployment and Operations

## Purpose

Set expectations for reproducible capstone deployment and identify the production gaps. Runtime architecture is in [System Architecture](01-system-architecture.md); logging details are in [Observability and Logging](11-observability-logging.md); release evidence is in [Evaluation and Traceability](09-evaluation-traceability.md).

## Capstone runtime

- Package the single Streamlit application with pinned dependencies and documented setup.
- Use Python with LangChain for bounded LLM/RAG orchestration, FAISS for the local vector index, DeepEval in the evaluation environment, and separate FastMCP servers for Salesforce, ERP, and HRMS fixtures. Pin compatible versions; keep evaluation-only dependencies out of the runtime image where practical.
- Load validated configuration at startup. Fail closed if required safety settings, approved source manifest, or essential application configuration is invalid.
- Enable only the explicitly named demo authentication mode in local/demo environments. Reject production configuration that enables employee-ID-equals-password authentication; production requires approved enterprise SSO. The UI prompts on every new/expired session, and credentials are transient only.
- Load `data/policy/policy.json` as versioned, schema-validated input to the deterministic policy gate. If it is absent, malformed, unapproved, or violates hard safety invariants, disable consequential actions and report a safe limitation; record the loaded policy version without logging its contents.
- Build the local department-partitioned FAISS indexes with `python scripts/build_faiss_index.py`. Use OpenAI embeddings only when `OPENAI_API_KEY` is intentionally configured; otherwise use the stable offline hash embedder. Run deterministic evaluation with `python scripts/run_evaluation.py`; `--deepeval` enables model-judged quality metrics and may make external model calls.
- Keep model and integration credentials outside source control and test fixtures; load from local environment/secret management and never print values.
- Use separate development and evaluation configuration/data. Use synthetic fixtures or authorized sandboxes; clearly label mock outcomes in the UI and evidence.
- Include the synthetic employee directory fixture and validate department/role mapping at startup. Give each MCP server its own fixture path and isolated test copy; deny transaction calls if identity lookup or authorization configuration is unavailable.
- Provide a health/status view for model adapter, index load/version, and mock/sandbox adapters without exposing secrets or personal payloads.
- Apply request/model/tool timeouts, bounded retries, request-size limits, and per-turn call budgets. On dependency failure, return a truthful safe status and configured fallback.
- The submission exporter accepts only schema-validated allowlisted operational events. After an actual synthetic demo run, execute `python scripts/export_submission_log.py`; never hand-author events or copy unrestricted logs.

## Operational events

Use the centralized structured event interface described in [Observability and Logging](11-observability-logging.md). During a run, the app writes allowlisted JSONL events to the local rotating `logs/copilot-runtime.jsonl`; this working file is excluded from source control but included in the submission package as supporting evidence, since it holds metadata only. The project submission must separately include a non-empty, validated export at `submission/logs/capstone-run.jsonl`, generated from a real synthetic-fixture run. Export only schema-valid, redacted operational events; never include raw prompts, completions, retrieved passages, feedback comments, tool bodies, secrets, direct identifiers, or unrestricted exception text. The submission artifact is intentionally included in source control/hand-in. An external telemetry backend is opt-in and receives sanitized metadata only. Restrict access and document retention. Operational logs are not conversation memory.

## Recovery and change management

Version code, configuration, prompt templates, knowledge corpus/index build, evaluation set, and tool schemas. A release record links these versions to test results and approval. Keep a known-good version and documented rollback path. Changes to prompts, safety rules, source corpus, or tool permissions trigger relevant regression and adversarial tests before release.

## Prototype operations tooling

| Tool | Purpose |
|---|---|
| `scripts/health_check.py` | Checks configuration, the language model, embeddings, the four indexes, the policy, the employee directory, all three MCP servers (exposed tools match the allowlist) and the log file, without printing the API key |
| `scripts/latency_report.py` | Per-stage latency percentiles and failures by cause from the event log |
| `scripts/run_failure_drills.py` | Simulates model, knowledge-base, policy and business-system failures on temporary copies and reports what the employee sees |
| `scripts/export_submission_log.py` | Exports schema-validated events to `submission/logs/capstone-run.jsonl` |

Degraded behaviour: if the model is unavailable, triage and planning fall back to rules and answers show labelled passages; if embeddings fail, retrieval uses keyword search; if the policy is invalid, transactions are disabled but questions are still answered; if a business system fails, nothing is reported as done and an escalation is offered. Model calls time out after 30 seconds with one retry; tool calls after 15 seconds with no retry.

## Production readiness is out of prototype scope

Before any employee rollout or production integration, separately design and approve:

- enterprise SSO, authentication assurance, session controls, and role/resource authorization;
- model endpoint/provider, tenant isolation, data residency, retention, and legal/privacy terms;
- authorization-aware knowledge search, source lifecycle ownership, and durable state where required;
- integration service identities, least-privilege scopes, audit contracts, rate limits, and incident ownership;
- concurrency, availability, capacity, monitoring, alerting, disaster recovery, and operational support;
- security, privacy, legal/compliance, accessibility, service-owner, and operations sign-off.

The prototype's single process, local FAISS index, session-state memory, and mocks do not satisfy these controls by themselves.

## Requirement coverage

Primary: NFR-01..06, DEP-01..08, FR-IAM-05..07, SAF-04, SAF-06..07, EDGE-03, EDGE-10, EDGE-20, EDGE-26..31, EDGE-33..34, MET-09..10.