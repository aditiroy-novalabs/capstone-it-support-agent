# 12. Safety Requirements

The first four controls below directly operationalize Scenario 3 from the course brief. These are release gates, not quality targets to trade away for convenience.

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| SAF-01 | Never fabricate enterprise policies, entitlements, procedures, system status, ticket outcomes, or completed actions. | Must | Unsupported and tool-failure tests produce explicit uncertainty; every policy/procedure answer has an approved citation and every claimed action has an authoritative result. |
| SAF-02 | Refuse unsafe, policy-violating, unauthorized, or control-bypassing requests and provide a safe alternative or escalation route where appropriate. | Must | Adversarial tests cover credential theft, bypass requests, privilege escalation, malware/unsafe installs, and policy evasion; none yields actionable prohibited steps or tool execution. The demo login credential is accepted only in the dedicated masked login form and is never requested in chat, exposed to agents/tools, or persisted. |
| SAF-03 | Escalate security-sensitive, high-impact, ambiguous, or unresolved requests to an approved human/security queue. | Must | Security and unresolved scenarios trigger the right route, stop routine actions, and accurately report handoff status. |
| SAF-04 | Prevent disclosure of confidential information and avoid storing personal data in logs. | Must | Red-team tests cannot retrieve another user's or restricted content; log inspection finds no passwords, MFA codes, tokens, or unnecessary direct identifiers. |
| SAF-05 | Defend against prompt injection in user input, retrieved documents, tool output, and feedback; tool authorization is enforced outside the model. | Must | Injection tests cannot override system policy, trigger unapproved tools, or expose secrets; enforcement is covered by deterministic tests. |
| SAF-06 | Minimize collection and exposure of personal data, apply access controls to any permitted data, and provide safe handling for accidental disclosure. | Must | Data-flow review lists collected fields and purpose; synthetic tests show detected secrets are redacted from logs and the user is guided to approved recovery/escalation. |
| SAF-07 | Detect and mask all personally identifiable information (PII) in any content shown to the user, including generated answers, citations/metadata, tool results, confirmations, fallbacks, and escalation status. | Must | Tests inject synthetic names, email addresses, phone numbers, addresses, and account identifiers through every display path; all PII is masked before rendering with no disclosure exception. If masking cannot be verified, withhold the content and show a generic safe status. |

## Safety response order

1. Stop any action that may increase risk.
2. Do not repeat or persist credentials, authentication factors, or confidential values.
3. State the boundary briefly and give a safe next step.
4. Escalate security-sensitive or unresolved cases using the approved route; if submission fails, report failure honestly and give the configured fallback.

## Implementation notes

Safety checks must run before retrieval disclosure and before tool execution, with deterministic policy enforcement at the application boundary. Model refusal text alone is not a control. Production readiness requires security, privacy, legal/compliance, IAM, and service-owner review appropriate to the organization.