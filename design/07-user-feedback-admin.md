# User, Feedback, and Admin Workflows

## Purpose

Specify the human-facing workflows around support, feedback, and configuration. The component boundaries are in [System Architecture](01-system-architecture.md); data minimization is in [Safety and Privacy](05-safety-and-privacy.md).

## Employee support experience

Every new session first shows a dedicated sign-in screen with masked employee ID and password fields. In this prototype, accept an active employee ID from the synthetic directory only when the entered password equals that ID. Validate outside chat and agent execution, clear the submitted widget values immediately, and show exactly `Invalid User` for unknown, inactive, or mismatched credentials. After successful sign-in, show only the authenticated employee's own name and department in the profile area. Do not otherwise disclose profile PII, persist credentials, or include them in logs. This is a demo-only simulation and cannot be enabled for production; production uses approved enterprise SSO.

After sign-in, the primary view is a Streamlit chat workflow with a clear response status, concise answer, citations, safe next step, and explicit action/escalation result. For supported actions, show a sanitized summary and target immediately before confirmation. Do not expose raw tool arguments, hidden reasoning, internal prompts, or unmasked PII. A failed or unknown action is visually distinct from success.

The user can request a human route, correct a misunderstanding, log out/reset the current session, and optionally submit feedback. The prototype sidebar also has demonstration controls: a planner prompt selector for the prompt comparison, memory and retrieval switches, and **Reset conversation**. Each reply shows captions for the triage result, planner outcome, memory used, retrieval mode and any policy rule applied. On logout, expiry, or reset, clear authenticated identity, department/role claims, session context, and pending confirmations; require sign-in again. An unauthenticated user cannot use chat/retrieval or transaction tools. Password-reset guidance after sign-in is separate and never asks for a password in chat.

## Service desk and security handoff

Generate a concise handoff from minimum necessary fields: issue category, sanitized summary, safe troubleshooting already attempted, relevant source/tool references, escalation reason, and required requester context. Exclude secrets, unrelated personal data, HR records, and unsupported conclusions. Route security-sensitive issues to the configured security queue and stop ordinary automation. Show the actual queue submission status/reference or configured fallback; never fabricate a ticket number.

## Feedback workflow

Collect optional rating/reason/comment using a pseudonymous interaction ID and minimal context. In the prototype, the **Rate the last answer** panel collects a rating from 1 to 5 and a reason code. Free-text comments are deliberately not collected, and each record has its own feedback ID but is not linked to the interaction ID. Each record stores the route, cited sources, up to eight PII-masked topic words and the policy version; never the question or answer text. Ratings with reason `unsafe` or `privacy` are stored for review but do not yet show the escalation route. Classify safety, privacy, stale content, and factuality feedback for prioritized human review. Redact secrets/PII where possible before storage and restrict access to review roles. Feedback is a signal, not ground truth.

The adaptation loop is: collect -> classify/de-identify -> human review -> propose versioned prompt/policy/tool/knowledge change -> run regression and adversarial evaluation -> approve/reject -> deploy with rollback -> monitor. No feedback directly mutates a live system.

## Policy JSON and RLHF workflow

The capstone implements feedback-informed preference adaptation through `data/policy/policy.json`, which the deterministic application policy gate loads as runtime policy. `data/feedback/feedback_store.jsonl` remains a separate store of ratings and reason codes; never copy raw comments or PII into the policy file.

The policy file has a schema version, policy version, typed rules, stable reason codes, and approval/change metadata. Rules use only allowlisted intents, fields, operators, and decisions; they are declarative data, never executable code or arbitrary expressions. In the prototype, feedback can produce two rule types: `decline_topic`, which declines questions on a topic not covered by the knowledge base, and `answer_style`, which limits answer length. Any other rule type makes the policy invalid. Missing, malformed, unapproved, or unsupported policy data fails closed for consequential actions.

```json
{
	"schema_version": 1,
	"policy_version": "1.1.0",
	"approved": true,
	"change": {
		"change_id": "FBK-b5082fa93a94",
		"approved_by_role": "policy_admin",
		"approved_at": "2026-10-17T18:09:19Z",
		"feedback_refs": ["<feedback id>", "<feedback id>"],
		"previous_version": "1.0.0",
		"summary": "2 answers about 'commission' were rated incorrect, and no well-rated answer used these terms."
	},
	"rules": [
		{
			"id": "decline-commission",
			"type": "decline_topic",
			"terms": ["commission"],
			"message": "Questions about commission are not covered by the approved knowledge base, so I can't answer them reliably. Please contact your Sales Operations or HR team for this information.",
			"reason_code": "TOPIC_NOT_IN_KNOWLEDGE_BASE"
		}
	]
}
```

Reviewers may use aggregated preferences to propose a policy change, but publication requires an authorized policy owner, schema and invariant validation, DeepEval plus deterministic regression/adversarial tests, an immutable version/change record, and atomic replacement with a known-good rollback. Policy JSON can guide or tighten workflow decisions only; it cannot relax authentication, authorization, PII masking, prohibited-action boundaries, or other non-overridable safety controls. This is policy-mediated RLHF-style preference optimization, not automatic online model training or user-feedback-driven policy mutation.

**Prototype pipeline.** `scripts/run_rlhf_pipeline.py` implements the loop: `status` shows the policy version, feedback counts and review queue; `propose` stages a rule when the same problem is reported at least twice (topic words also used in well-rated answers are never proposed for declining); `evaluate <id>` compares behaviour under the current and proposed policy on fixed test questions; `approve <id> --role policy_admin` publishes a new version with a change record and keeps the previous version in `data/policy/history/`; `reject` and `rollback` complete it. The policy is read on every request, so an approved change applies from the next message.

## Admin and content workflow

For the capstone, use a documented manual review/publish process if a role-protected admin interface is not implemented. In the prototype, policy changes are approved from the command line by naming the `policy_admin` role; the role is not verified against a real identity, and there is no admin interface for knowledge or configuration changes. Track source owner, version, approval state, audience, effective/review dates, and withdrawal. Exclude unapproved content. Configuration changes to allowlists, scopes, queues, or thresholds require an authorized application administrator, review, and a minimized audit event. Separate employee transaction scopes (Finance/ERP, HR/HRMS, Sales/Salesforce, CXO/all three) from service desk, application administration, and security response permissions.

## Requirement coverage

Primary: PER-01..08, FR-ESC-02..03, FR-FB-01..02, FR-ADM-01..02, FBK-01..05, EDGE-19..20, NFR-02.