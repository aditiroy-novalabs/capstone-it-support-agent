# 3. User Personas

The primary personas below reflect the supported employee workflows. Department and role are resolved from trusted identity context, never from chat text. Validate transaction policy and escalation ownership with each system owner before integration.

| ID | Persona | Needs and workflow | Boundaries | Priority | Acceptance criteria |
|---|---|---|---|---|---|
| PER-01 | Employee seeking shared support | Sign in for a session, then ask for password-reset/MFA guidance, application help, approved knowledge, or a human handoff. | Login credentials are entered only in the dedicated masked demo login form, never chat; no password or MFA secret is requested by support agents; transactions still require trusted department authorization. | Must | Every session requires login; support/password-reset tests give approved guidance without revealing account data, and unresolved/security-sensitive issues route safely. |
| PER-05 | Finance Employee | Find approved Finance/ERP How-To instructions, generate supported reports, and, when a Finance Manager, open or close reporting periods through ERP workflows. | Finance Analysts and Finance Managers can use eligible Finance reporting; only Finance Managers can open/close periods. Both roles receive IT guidance and Finance content, not HR/Sales-only content; ERP is their only business transaction server. | Must | Both Finance roles can request the supported balance sheet; Finance Managers can open/close eligible periods, Finance Analysts are denied those operations, and CXO roles can access Finance workflows; IT is visible to all while cross-domain business content/calls remain denied. |
| PER-06 | HR Employee | Find approved HR/HRMS How-To instructions and update an employee's reporting manager through HRMS. | HR Specialists and HR Managers may use the manager-change workflow; both receive IT guidance and HR content, not Finance/Sales-only content. HRMS is their only business transaction server. Employee PII is masked in every user-visible result. | Must | HR Specialist/Manager changes require confirmation and pass target/cycle checks; other HR roles and cross-domain calls are denied; all authenticated departments can retrieve IT guidance. |
| PER-07 | Sales Employee | Find approved Sales/Salesforce How-To instructions, associate eligible leads/opportunities, and convert eligible paid quotes; request opportunity-owner changes through escalation. | Sales Representatives and Sales Managers may use the two supported Salesforce transactions; both receive IT guidance and Sales content, not Finance/HR-only content. Owner changes are never a direct transaction. | Must | Eligible Salesforce workflows complete against fixtures for either Sales role; unsupported roles and cross-domain calls are denied; owner changes route to a manager. |
| PER-08 | CXO Employee | Find approved How-To instructions across departments and initiate approved transactions across Salesforce, ERP, or HRMS when needed. | May retrieve IT and all department knowledge and use the supported business transaction families, but cannot bypass operation-specific role rules, system checks, confirmation, audit, or PII masking. | Must | CXO can retrieve each approved domain book and reach the supported transactions while still being blocked by invalid evidence, business conditions, or missing confirmation. |

## Supporting stakeholders

These roles support governance and human handoffs; they are not default business-transaction personas and do not gain Finance/HR/Sales transaction scopes by virtue of their support role.

| ID | Stakeholder | Responsibilities and boundaries | Priority | Acceptance criteria |
|---|---|---|---|---|
| PER-02 | Service Desk Agent | Continue authorized support cases using sanitized context and safe steps already attempted; cannot impersonate an employee or bypass system authorization. | Should | Handoffs contain a concise summary and references while excluding secrets and unnecessary personal data. |
| PER-03 | Application Administrator | Maintain approved content, MCP allowlists, policy configuration, and integration settings through audited, role-scoped review. | Should | The prototype documents an authorized manual publish/configuration process; non-admin changes are rejected. |
| PER-04 | Security Responder | Receive account-compromise, suspicious MFA, and security incident escalations through established channels; does not use the copilot to investigate or disclose incident data. | Must | Security signals stop routine automation and provide the configured security route without exposing protected data. |

## Discovery questions

- Which trusted identity source provides the employee ID, department, role, active status, and manager relationship?
- Which system owners approve ERP period-close/report rules, HRMS manager-change rules, Salesforce workflows, and CXO access scope?
- Which manager queue receives opportunity-owner change requests, and which human queues own identity and security escalations?
- What data classification and retention rules apply to prompts, transcripts, and tool responses?
- Which knowledge and policy owners approve shared guidance and define precedence when sources conflict?