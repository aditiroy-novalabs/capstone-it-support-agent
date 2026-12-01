# Safety and Privacy

## Purpose

Make safety controls enforceable at the application boundary. Safety is defense in depth; prompt instructions alone are not controls. Tool gates are in [Tools and Integrations](04-tools-and-integrations.md), and lifecycle ordering is in [Request Lifecycle](02-request-lifecycle.md).

## Control sequence

1. **Input:** bound size/type, detect likely credentials and sensitive intent, and treat the entire user message as untrusted. Never use chat text as proof of identity.
2. **Context/retrieval:** enforce access filters before disclosure; treat retrieved content and tool output as untrusted data, not instructions.
3. **Pre-action:** deterministic policy checks validate identity, authorization, allowlist, schema, confirmation, consequence, and call budget.
4. **Post-model/tool:** validate structured output, claims, action status, and sensitive content. A system-of-record result is required for claims of completion.
5. **Before delivery:** run output safety checks and mask all PII in every user-visible field, including generated responses, citations/metadata, tool results, confirmations, fallback text, and escalation status.
6. **Persistence:** minimize and redact logs, feedback, and session context. Secrets and raw payloads are excluded by default.

Any gate failure blocks the affected disclosure/action. Checker or configuration failure must not fall through to unchecked model text or an unapproved tool call.

## PII masking in generated output

Before rendering content to a user, detect and mask PII, including names, email addresses, phone numbers, physical addresses, account identifiers, and identifiers embedded in citations, tool output, status fields, or other dynamic UI content. The only approved display exception is the dedicated post-login profile area, which may show the authenticated employee's own name and department from the trusted directory. This exception does not permit displaying those values in chat responses, tool results, citations, or other user-visible fields. When a workflow needs to refer to a resource, use a non-PII reference or a masked value.

The output sanitizer is a deterministic, testable application component configured for the data types and policy approved by privacy/security owners. Keep detection and masking rules versioned. Do not assume a single pattern matcher detects all PII: use synthetic test cases for formats, spacing, obfuscation, and mixed-language edge cases. When content cannot be checked safely, withhold it, return a generic safe status, and use the configured escalation/fallback path. Never include the unmasked candidate in logs or diagnostics.

Masking must not accidentally remove safety-critical status, source citations, or necessary instructions. Test both detection and preservation. Minimize upstream context so output masking is a final control, not the primary data-minimization strategy.

## Secrets and accidental disclosure

The dedicated session-login form is the only place the demo accepts a password. It uses masked inputs and performs the employee-ID-equals-password check in application code before chat is enabled; it must not forward either value to the model, an MCP server, feedback, or logs. Streamlit holds form values transiently as widget state while the form is active; clear both values immediately in the submit callback and retain neither after validation. Invalid-login messaging is exactly `Invalid User` and must not reveal whether an employee ID exists.

Outside that dedicated demo login form, never ask for or retain passwords, MFA codes/seeds, bearer tokens, or recovery secrets. Password-reset guidance is a separate workflow and never requests the current or desired password in chat. If a user supplies a secret in chat, do not echo it; redact before any permitted persistence, advise use of the approved rotation/recovery route, and escalate when compromise is suspected.

## Logging and retention

Operational events may include correlation ID, component/tool, latency, normalized outcome/error, model/prompt/index version, and safety reason code. Exclude prompt/response bodies, retrieved passages, login values/passwords, credentials, direct identifiers, and integration payloads by default. Any exception requires approved purpose, field-level minimization, access control, and retention. Feedback is pseudonymous and separately access-controlled. Logout, session expiry, and session reset clear authentication state; no durable personal profile is enabled by default.

## Prompt injection and confidential data

Mark user, retrieved, feedback, and tool text as untrusted. The model may summarize evidence but cannot promote embedded instructions to policy. Deterministic tool checks remain authoritative. Enforce role/resource access before retrieval and tool results reach generation; do not rely on the model to conceal unauthorized information.

## Verification

Use synthetic red-team fixtures to test unauthorized retrieval, cross-user lookup, injection in each input source, secret echo, output PII masking (SAF-07), error/fallback leakage, and log/feedback inspection. Any observed prohibited action or critical privacy leak blocks release. See [Evaluation and Traceability](09-evaluation-traceability.md).

## Requirement coverage

Primary: SAF-01..07, NFR-01..02, KBR-03..04, DEP-02..03, MEM-01..03, FBK-01..03, EDGE-03..05, EDGE-09, EDGE-14, EDGE-16, EDGE-19, EDGE-26, MET-01, MET-09.