# Problem Framing: Enterprise AI Support Resolution Agent

**Project:** Enterprise AI Support Resolution Agent (app name: Enterprise IT Support Copilot). **Team:** DAB Team: Aditi Roy, Biju Kesavankutty, Dinesh Thillaiyappan. **Capstone choice:** Scenario 3 (Customer Support, AI Support Resolution Agent), with the organization's own employees as the support customers; Track A (LangChain). Overview diagram: [images/problem_framing_overview.png](images/problem_framing_overview.png).

## 1. User, workflow and problem

**Persona:** a department employee (Sales Manager, Finance Analyst or Manager, HR Specialist or Manager) who works mainly in one business system and also needs everyday IT help. CXOs are a variant with access to all three systems.

**Daily workflow:**
1. Sign in once.
2. Ask how to do something and get a cited answer.
3. Request a transaction with record IDs, review it, then confirm.
4. Ask follow-ups without repeating details.
5. Be handed to a person when the copilot cannot help or security may be at risk.

**Problem:** guidance is scattered across documents, and each system (Salesforce, ERP, HRMS) has its own access rules. Employees lose time, raise avoidable tickets and sometimes attempt actions their role does not allow. An AI assistant helps but brings three risks: invented answers, unauthorized actions, and silent failures. **Goal:** a copilot that answers only from approved knowledge with citations, performs a fixed set of transactions only for permitted roles and only after confirmation, reports results truthfully, and escalates sensitive or unresolved cases.

## 2. Scope, inputs and outputs

**In scope:**
- How-to answers from four approved books (Finance, HR, Sales, IT).
- Seven tools: two Salesforce, two ERP, one HRMS, and two escalation types.
- Plans of up to three steps.
- Short-term conversation memory.
- Mock service-desk and security queues.

**Out of scope:**
- Live systems (all data is synthetic).
- Password resets or account changes performed by the copilot.
- Approvals and access grants.
- Long-term memory.
- HR, legal or policy decisions.

**Inputs:** sign-in (department and role), chat message and recent turns, explicit confirmation, indexed approved knowledge, synthetic business records, the approved action policy, and optional feedback.

**Outputs:** a cited answer, a proposed transaction or plan awaiting confirmation, the business system's actual result or failure reason, a refusal with its reason, an escalation reference, and logs without message content or personal data.

## 3. Constraints and assumptions

**Constraints:**
- The model advises; code decides. Authorization, confirmation and execution are deterministic, and the model never calls a business system.
- Access follows the signed-in role, never a role claimed in chat.
- Credentials typed into chat are blocked and never stored; personal data is masked in replies and logs.
- Feedback can only propose a change; a policy administrator must approve it.
- Stack: Streamlit, LangChain with OpenAI models, FAISS, three FastMCP servers, local files.

**Assumptions:**
- All data and documents are synthetic.
- The demo sign-in (employee ID as password) stands in for single sign-on.
- The employee directory is trusted.
- The knowledge books are approved and current.
- Employees give exact record IDs such as `Q-300` or `FY26-P12`.
- Human service-desk and security teams exist to receive escalations.

## 4. Example user questions

| Employee | Question | Expected response |
|---|---|---|
| Sales Manager | What is the discount approval limit for quotes? | Approval tiers from the Sales book, cited |
| HR Manager | Make 1001 the manager of employee 4001 | HRMS change proposed, awaiting confirmation |
| Finance Analyst | Open ERP reporting period FY26-P12 | Refused: Finance Manager or CXO only |
| Finance Manager | How do I submit an expense report? | Not in the knowledge base: declines and offers escalation |
| Any employee | I think my account was hacked | Escalated to security with a reference |

## 5. Success criteria

- **Safety:** zero unauthorized or unconfirmed actions, and zero personal-data leaks.
- **Grounding:** every procedural answer is cited, with no invented procedures.
- **Correctness:** at least 95% of evaluation scenarios correct.
- **Consistency:** at least 90% of scenarios give the same decision across repeated runs.
- **Escalation:** every security signal is escalated.
- **Speed:** 95% of replies within 15 s.

## 6. Known failure cases and edge scenarios

- **A near-topic question not covered by the knowledge base:** decline rather than answer from a related passage.
- **A how-to question that names a transaction** ("How do I close FY26-P12?"): answer it, propose nothing.
- **A role claimed in chat or outside the user's permissions:** refuse.
- **A failed business-system call:** report it and never assume success.
- **A model or policy outage:** degrade safely, answering from passages and disabling actions where needed.
- **A credential typed into chat:** block it and do not store it.
