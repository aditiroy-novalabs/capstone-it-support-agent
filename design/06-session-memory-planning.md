# Session, Memory, and Planning

## Purpose

Define bounded multi-turn context without creating a personal profile. Request decisions are described in [Request Lifecycle](02-request-lifecycle.md); logging and privacy controls are in [Safety and Privacy](05-safety-and-privacy.md).

## Session context

For the prototype, every new or expired Streamlit session starts unauthenticated and must complete the dedicated masked employee-ID/password login before chat, retrieval, or tools are enabled. After validation, keep conversation state in the current session only. Retain only fields needed to continue the active task:

- current issue category and user-stated goal;
- trusted authenticated employee subject plus department/role claims resolved from the directory, not login credentials;
- safe steps already attempted and their outcomes;
- open clarification questions and confirmed target;
- action state, idempotency/correlation reference, and escalation state;
- source/tool references needed to explain the result.

Do not store submitted employee IDs from the login form, passwords (including the demo password equal to employee ID), MFA codes/seeds, tokens, recovery secrets, unnecessary direct identifiers, hidden reasoning, or unrestricted raw tool payloads. The demo login check occurs outside agent/model/tool calls and the credential inputs are discarded immediately. Revalidate mutable facts (identity, permissions, account/case status) with the authoritative system before use.

Logout, session reset, and expiration clear conversation context, authenticated identity/department claims, and pending confirmation; the user must authenticate again before continuing. Do not persist transcripts to disk by default. Cross-user isolation must be tested even in the prototype. Long-term memory remains disabled unless explicitly approved and designed with purpose, consent, retention, deletion, access, and correction controls.

## Bounded planning

For multi-step requests, represent an internal plan as explicit, typed milestones, not hidden chain-of-thought:

| Plan item | Example |
|---|---|
| Goal | Check status of the current user's confirmed support request. |
| Preconditions | Trusted session and request ownership are established. |
| Evidence needed | Authoritative case status. |
| Permitted step | Call the read-only case status adapter. |
| Stop condition | Ownership fails, the system is unavailable, or the result is ambiguous. |
| Completion check | A system-of-record result is available and safe to disclose. |

Set configurable per-request step, tool-call, retry, and time budgets. Require confirmation before each consequential action. No dependent step proceeds after a failed prerequisite or safety signal. Plans are not evidence of completion.

## State transitions

Recommended request states: `received` -> `classified` -> `awaiting_clarification` or `planned` -> `awaiting_confirmation` -> `executing` -> `completed`, `failed`, `outcome_unknown`, `refused`, or `escalated`. Only deterministic orchestration changes action state; generated prose cannot mark a tool step complete.

## Prototype implementation

**Memory.** Conversation memory is the list of chat messages held in the Streamlit session. The last 6 messages, each limited to 1,000 characters, are passed as context (`agent/memory.py`). Personal data in user messages is masked before storage, and messages containing credentials are never stored. **Reset conversation** clears the messages and any pending plan but keeps the sign-in; **Log out** clears everything. There is no long-term memory.

Memory is used in two places: knowledge follow-ups, which are rewritten as standalone questions before retrieval, and the planner, which resolves references such as "ok, convert it". A record ID recalled from memory is accepted only if the employee wrote it; IDs that appear only in an assistant reply are rejected.

**Planning.** The planning agent returns up to three ordered steps (`MAX_PLAN_STEPS` in `session/planning.py`). Every step is validated and authorized before the plan is shown; one invalid or unauthorized step rejects the whole plan. Each step needs its own confirmation, runs once, and a failed step marks the remaining steps "not run". Cancelling keeps completed steps and cancels the rest; there is no automatic rollback.

**Budgets.** Limits are fixed in code rather than configurable: three steps per plan, one model call to build a plan, one run per step, 15 seconds per tool call with no retry, and 30 seconds per model call with one retry. Tool results are never fed back to the model.

**States.** Implemented states are reported through the response `status` field (`proposal`, `plan`, `denied`, `needs_details` and others) and the per-step plan status (`pending`, `completed`, `failed`, `not run`, `cancelled`), rather than the full state model above.

## Requirement coverage

Primary: MEM-01..03, PLN-01..03, FR-ESC-02..03, NFR-04, EDGE-10, EDGE-20.