# Observability and Logging

## Purpose

Define what the copilot records, how events are correlated, where telemetry is sent, and how privacy is enforced. Logs are operational metadata, not conversation history, evidence for an answer, or a source of authority. Tool contracts are in [Tools and Integrations](04-tools-and-integrations.md); deployment assumptions are in [Deployment and Operations](08-deployment-operations.md).

## Logging objectives

Operational events must support latency and failure diagnosis, safe-action verification, release/version traceability, and aggregate evaluation without recording raw user content. Keep event generation centralized behind an application logging interface so UI, agents, retrieval, and tool adapters do not choose their own payload policy.

## Event flow

```mermaid
flowchart LR
    UI[UI and request controller] --> EV[Allowlisted event builder]
    AG[Agent and model adapter] --> EV
    KB[Knowledge service] --> EV
    TG[Tool and MCP gateway] --> EV
    EV --> RED[Schema validation and redaction]
    RED --> LOCAL[Structured local log, prototype]
    RED -. explicitly enabled and approved .-> OBS[Sanitized telemetry backend]
    RED -->|reject event| DROP[Drop unsafe event and emit safe diagnostic]
```

The event builder accepts named event types and structured fields only. It does not accept arbitrary prompt, response, retrieved-text, or tool-payload blobs. Validate and redact before writing to any sink.

## Event contract

Use one structured JSON event per lifecycle event, with a versioned schema. Recommended fields:

| Field | Purpose | Example or constraint |
|---|---|---|
| `schema_version` | Evolve event format safely. | String, such as `1`. |
| `timestamp` | Order and compare events. | UTC RFC 3339 timestamp. |
| `event_id` | Deduplicate/refer to one event. | Random opaque identifier. |
| `interaction_id` | Correlate one request across components. | Random opaque ID; no email, username, or ticket ID. |
| `event_type` | Identify lifecycle activity. | Implemented: `request_started`, `model_completed`, `retrieval_completed`, `tool_completed`, `tool_failed`, `safety_blocked`, `dependency_failed`, `response_delivered`, `feedback_submitted`. |
| `stage` | Attribute latency and failures to a step of the request. | Implemented: `request`, `triage`, `planning`, `query_rewrite`, `retrieval`, `embedding`, `answer_drafting`, `tool`. |
| `component` | Attribute the event. | Allowlisted component/agent/tool name. |
| `outcome` | Summarize result without payload. | Allowlisted value such as `success`, `blocked`, `failed`, `timeout`, `unknown`. |
| `duration_ms` | Measure latency. | Non-negative number when applicable. |
| `reason_code` | Support aggregate diagnosis. | Stable, non-sensitive enum; no free-form exception text. |
| `versions` | Reproduce behavior. | Model/provider label, prompt version, index/corpus version, tool schema/version, application build; never credentials. |
| `counts` | Quantify bounded activity. | Number of model, retrieval, tool calls; masked-field counts only where approved. |
| `environment` | Separate test/development/production telemetry. | Allowlisted environment label. |

The prototype implements `schema_version`, `timestamp`, `event_id`, `interaction_id`, `event_type`, `component`, `outcome`, `reason_code`, `duration_ms` and `stage`. The `versions`, `counts` and `environment` fields are not yet logged; versions are recorded in the evaluation results instead.

Do not use a raw user identifier as a correlation key. If a security-approved audit needs an actor reference, use a separately governed pseudonymous value with access and retention controls; keep it out of general operational telemetry.

## Data exclusions and redaction

Never record raw prompts, completions, chat transcripts, retrieved passages, feedback comments, tool request/response bodies, credentials, authorization headers, access tokens, direct personal identifiers, or unrestricted exception text by default. Avoid logging message fragments, even when described as “debug context.”

Only log operational facts from an allowlist. Reject unknown fields. Normalize errors to stable categories before event creation. Apply deterministic secret/PII scrubbing as defense in depth, but do not use scrubbing to justify sending raw content to a sink. If an event fails schema validation or redaction, drop the unsafe event; record at most a safe failure counter/reason code without the rejected value.

Do not log the unmasked candidate when SAF-07 output masking occurs. If approved aggregate telemetry requires a masking metric, emit only an allowed count/category and never the original value or a reversible representation.

## Sinks and runtime behavior

- **Capstone runtime:** Python standard logging with a JSON formatter writes allowlisted events as JSON Lines (one JSON event per line) to the rotating local file `logs/copilot-runtime.jsonl`. Keep this working log outside source control, restrict file permissions, and document how to clear it. Because it holds only allowlisted metadata, the capstone submission includes it as supporting evidence, after a check that it contains no message content, credentials or personal data. Do not create a transcript or persist session content through the logging path.
- **Required submission artifact:** Include `submission/logs/capstone-run.jsonl` in the project submission. Generate it from an actual reproducible run using synthetic fixtures, via an explicit export step that selects the run's events, revalidates the event schema/redaction, and writes only safe events. Do not substitute the runtime log for this artifact, hand-author events, or include prompts, completions, retrieved text, tool bodies, credentials, direct identifiers, or unrestricted exception text. The runtime log may be included alongside it as supporting evidence, but this export remains the curated record of a single run. The artifact must be non-empty, parse as one valid event per line, and show representative lifecycle outcomes; include blocked/failed outcomes when the demonstration run exercises them. This submission file is intentionally tracked in source control; the runtime log is not, and is added to the submission package only.
- **Optional telemetry (not implemented in the prototype):** A backend such as Langfuse may receive sanitized event/span metadata only when explicitly configured and approved. Disable payload capture, prompt/completion capture, and automatic instrumentation that exports content. Keep the prototype usable if no telemetry backend is configured.
- **Production:** Select centralized storage, encryption, access controls, retention/deletion, residency, alert routing, and audit separation with security/privacy/operations owners before rollout.
- **Logging failure:** Logging must not cause the UI to reveal data or falsely report an action. A sink outage increments an in-process safe error counter and does not trigger an unbounded retry. For any future operation whose policy explicitly requires an audit record before execution, fail that operation closed when the audit write cannot be confirmed; this requirement must be designed and approved per action.

Logs are not durable workflow state. Do not reconstruct session memory, user profiles, ticket status, or tool outcomes from log files.

## Minimum events

Record lifecycle boundaries and normalized outcomes: request accepted/rejected; model call started/completed/failed; retrieval completed/no-hit/conflict; policy or safety gate blocked; tool/MCP call allowed/denied/completed/failed/timed out; output checked/masked/withheld; escalation submitted/failed; response delivered; dependency or logging sink failure. Keep event detail proportional to operational need and avoid one event per token or internal reasoning step.

## Access, retention, and verification

Document owners, reader roles, retention, deletion, backup, and incident access for each sink. Keep development/evaluation telemetry separate from production and use synthetic fixtures. Test that representative secret/PII values are absent from local and exported logs after both successful and failed flows, including MCP tool failures; also test schema rejection, unsafe-event rejection during export, sink outage, rotation, and event correlation. Verify the submitted artifact is non-empty, valid JSONL, and corresponds to the recorded synthetic run. Secret scanning must include generated logs and evidence artifacts.

## Requirement coverage

Primary: NFR-01, NFR-05..06, SAF-04, SAF-06..07, DEP-02..03, DEP-08, EVA-01, EVA-03..05, TOOL-01..10, EDGE-03, EDGE-09, MET-09..10.
