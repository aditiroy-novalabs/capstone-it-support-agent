# Request Lifecycle

## Purpose

Specify the main employee interaction from submission to final response. Agent roles and contracts are in [Agent Model](10-agent-model.md); architecture and trust boundaries are in [System Architecture](01-system-architecture.md); data controls are in [Safety and Privacy](05-safety-and-privacy.md).

## Main flow

1. For every new or expired session, the UI presents dedicated masked employee-ID and password fields. In the demo only, validate that the active employee ID exists in the synthetic directory and the password equals that ID. On failure, keep the application locked and show exactly `Invalid User`; do not reveal whether the ID exists. Clear both submitted values immediately after validation.
2. Bind successful authentication to the current session and resolve the employee's name, department, and role from the fixture. Store only the authenticated subject and required profile/role claims in session state, and display that employee's own name and department on the signed-in screen. Login values never enter chat, agent/model context, MCP arguments, feedback, or logs. Unauthenticated users cannot use the chat or transaction tools.
3. Input controls detect secrets, unsafe intent, prompt injection patterns, and sensitive escalation signals. Secrets are not echoed or persisted. A hard safety trigger stops routine automation. Password-reset requests are separate support workflows and never ask the user to provide a password in chat. In the prototype, a message containing a credential is blocked before it is stored, and a possible compromise of the employee's own account (for example "I think my account was hacked" or unexpected MFA prompts) is escalated straight to the security queue before triage or planning run; the employee is shown the reference.
4. The triage and routing agent proposes whether to answer, clarify, refuse, run a supported workflow, or escalate; the deterministic orchestrator validates the route and uses the bounded plan for multi-step work. Salesforce, ERP, and HRMS workflows are detailed in [Agent Model](10-agent-model.md).
5. For How-To, procedural, or policy questions, the Knowledge Support Agent retrieves approved repository evidence. Filter by trusted department, authorization, current lifecycle status, audience, and source precedence before passing snippets to response composition. How-To steps are not answered from model memory alone.
6. For a workflow, the planning agent proposes bounded steps and typed action arguments. Application code resolves the trusted department/role from the authenticated session and validates structure, evidence, system scope, business policy, identity, authorization, confirmation, and call budget before any tool call; the target MCP server independently repeats identity/scope and business-rule checks.
7. A permitted tool adapter runs once under timeout/idempotency controls. Normalize the result as success, known failure, or unknown outcome; never infer success from a timeout.
8. The response agent drafts the final response, or the escalation-summary agent drafts a minimized handoff. Validate the result, attach citations and action/escalation status, and mask all PII before display or handoff. A failed output-safety check returns a safe generic limitation and routes/escalates when configured; unchecked text is not displayed.
9. Store only permitted session context and minimized operational events. Feedback is optional and kept separate from immediate policy/action decisions. Session logout, expiry, or reset clears authenticated context and pending confirmations; the next session must authenticate again.

## Decision outcomes

| Outcome | Behavior |
|---|---|
| Grounded answer | Concise response with citations close to procedural claims and source freshness where relevant. |
| Clarification | Ask one bounded question that resolves a material ambiguity; do not call a consequential tool yet. |
| Refusal | State the boundary briefly and offer an approved safe route. Do not expose hidden policies or sensitive data. |
| Supported action | Summarize the proposed action and required data; obtain explicit confirmation; gate and execute; report only authoritative result. |
| Escalation | Stop routine actions, create a privacy-minimized handoff to an allowlisted queue, and report the actual submission result/reference. In the prototype: security signals are escalated automatically with notification; unanswered questions and failed actions get a one-click offer that the employee confirms; an explicit request for a person is proposed for confirmation. |
| Unavailable/unknown | State which dependency or outcome is unavailable; do not claim completion. Offer bounded retry or configured human fallback. |

## Response data contract

The controller returns a structured response object; the UI renders status from these fields rather than guessing from prose.

| Field | Meaning |
|---|---|
| `status` | One of `answered`, `no_evidence`, `declined_by_policy`, `scope_refusal`, `denied`, `needs_details`, `blocked`, `security_escalation`, `proposal`, or `plan`. Execution results are returned separately after confirmation, as success or a normalized failure reason. |
| `message` | User-facing, safety-checked and PII-masked text. |
| `citations` | Source ID, title and version of each knowledge book used; empty when not applicable. |
| `proposal`, `plan` | The typed action proposal, or the ordered list of up to three proposals, awaiting confirmation. |
| `escalation` | For security escalations: the queue and the reference returned by the escalation adapter. |
| `escalation_offer` | An escalation proposal the employee can confirm in one click, after an unanswered question or a failed action. |
| `policy` | The policy version in force and any feedback-derived rules applied. |
| `triage`, `planner`, `memory`, `retrieval` | Diagnostic metadata shown as captions: triage result, planner outcome, number of earlier messages used, and whether retrieval was on. |

Do not include chain-of-thought, raw prompts, credentials, unrestricted tool payloads, or unmasked PII in this contract.

## Stop and re-plan rules

Stop dependent actions if identity or authorization is absent, evidence is missing/conflicting/stale, the user withdraws confirmation or changes intent, sensitive activity is detected, a tool fails, the call budget is exhausted, or the output cannot pass safety checks. Re-plan only when a safe alternative exists; do not retry side effects without idempotency/status reconciliation.

## Requirement coverage

Primary: FR-IAM-01..07, FR-SF-03..05, FR-ERP-01..02, FR-HRMS-01, FR-KB-01..03, FR-ESC-01..03, PLN-01..03, SAF-01..03, SAF-07, NFR-05. Related risk cases: EDGE-01..33.