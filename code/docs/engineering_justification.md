# Engineering and Product Justification

## 1. Summary

The Enterprise IT Support Copilot is a support resolution agent (capstone Scenario 3) for Finance, HR and Sales employees. It answers how-to questions from approved knowledge, carries out routine transactions in Salesforce, ERP and HRMS, remembers the conversation, learns from feedback, and escalates sensitive or unresolved cases to people.

The design follows one principle: **the language model advises; the application decides.** The model interprets requests, plans actions and writes answers. Identity, permissions, confirmation, execution and the reported result are all handled by deterministic code and by the business systems themselves. Every major design decision follows from this.

The build follows **Track A (framework-based)**, using **LangChain** for model and embedding access, with a deliberately custom controller instead of an autonomous agent framework, for reasons explained in section 4.

## 2. Product justification

### The user and the problem

The primary user is a department employee who works mainly in one business system and also needs everyday IT help. Their daily friction is finding the right procedure across separate documents, carrying out small transactions in different systems with different access rules, and getting a person involved when something is unclear or risky. The full framing is in the Problem Framing document.

### Why these capabilities

| Capability | Why it matters to the user |
|---|---|
| Cited answers from approved knowledge | Employees need the organisation's actual procedure, not generic advice. Without retrieval, the model guessed discount limits ("around 5–10%") that were not company policy. |
| Transactions with confirmation | Completing routine work in the same conversation saves switching systems, while confirmation keeps the employee in control |
| Multi-step plans | Real tasks come in sequences, such as opening a period, closing it and producing its balance sheet |
| Conversation memory | Employees ask follow-ups ("and what if it isn't paid?") and refer back ("ok, convert it"); without memory, every message must repeat every detail |
| Learning from feedback | Employees are the first to notice wrong answers; their feedback fixed one that no automated check caught |
| Escalation | Some cases need a person: possible account compromise, questions the knowledge base can't answer, failed actions |

### Scope decisions

The copilot does a few things reliably rather than many things loosely:

| In scope | Deliberately excluded | Reason |
|---|---|---|
| Seven transactions with clear business rules | Free-form actions or arbitrary API calls | Each transaction can be validated, authorized and tested |
| Four approved knowledge books | Open web or unreviewed documents | Answers must be traceable to approved sources |
| Short-term memory | Long-term memory and user profiles | No approved purpose, consent or retention policy for profiles |
| Guidance on password and VPN issues | Resetting passwords or changing access | Privileged actions need identity verification the copilot cannot provide |
| Mock business systems with synthetic data | Live enterprise systems | A prototype must not touch real records |

## 3. Architecture

```
Employee
   │  signs in (identity, department, role)
   ▼
Streamlit chat interface
   │
   ▼
Controller (orchestrator/controller.py) — deterministic
   │  credential check · security-signal check · routing · authorization · confirmation · reporting
   │
   ├──► Triage agent ─────────┐
   ├──► Planning agent ───────┼──► LangChain → OpenAI gpt-4o-mini   (advice only; no tool access)
   ├──► Knowledge agent ──────┤
   │      └─ Response composer┘
   │      └─ Knowledge service → access filter → FAISS search (LangChain OpenAI embeddings)
   │
   ├──► Policy gate (data/policy/policy.json) — role rules and approved feedback rules
   │
   └──► MCP gateway — allowlist · signed identity · time limit
           ├──► Salesforce MCP server ─┐
           ├──► ERP MCP server ────────┼── each re-checks identity, role and business rules
           └──► HRMS MCP server ───────┘
   │
   ▼
Output safety (validation, personal-data masking) → reply, sources, status
Event log (metadata only) · feedback store · escalation queue
```

| Component | Responsibility |
|---|---|
| Controller | Decides what happens to every message; the only path to any action |
| Triage agent | Classifies the message as a question, transaction or unclear |
| Planning agent | Proposes one to three transactions as structured data |
| Knowledge agent and response composer | Retrieve approved passages and write a cited answer |
| Policy gate | Applies role and department rules and approved feedback rules; fails closed if the policy is invalid |
| MCP gateway and servers | Make tool calls with signed identity; each server enforces its own checks |
| Output safety | Validates replies and masks personal data before display |
| Monitoring | Writes metadata-only events with stage timings and failure causes |

## 4. Framework usage (Track A: LangChain)

### Frameworks and libraries used

| Framework | Used for | Why |
|---|---|---|
| **LangChain** (`langchain`, `langchain-openai`) | Calling the chat model through prompt templates and output parsers, and creating embeddings | A standard, provider-independent interface; switching model or provider is a configuration change |
| **OpenAI** `gpt-4o-mini` | Triage, planning, question rewriting and answer drafting | Good instruction-following and structured output at low cost and latency; run at temperature 0 for consistency |
| **OpenAI** `text-embedding-3-small` | Embedding knowledge passages and questions | Strong semantic matching at low cost |
| **FAISS** | Vector search, one index per department | Fast, local, no external service; per-department indexes support access control |
| **FastMCP** | The Salesforce, ERP and HRMS tool servers | The Model Context Protocol gives each system a separate, typed tool interface, like a real integration boundary |
| **Pydantic** | Strict argument schemas for every tool | Rejects unknown fields and malformed IDs before any call |
| **Streamlit** | The chat interface | A working interface quickly, with session state for memory |
| **DeepEval** | Faithfulness and answer-relevancy judging in evaluation | Standard LLM-judged metrics alongside the deterministic checks |

All versions are pinned in `requirements.txt`.

### Where a framework was deliberately not used

LangChain offers agent components that bind tools to the model and let it call them in a loop: the model calls a tool, reads the result, and decides what to do next. The copilot does not use these. Orchestration is a custom, deterministic controller instead.

| Concern | With a tool-calling agent loop | With the deterministic controller |
|---|---|---|
| Who triggers a change to business records | The model | The employee's confirmation, after code-based checks |
| Authorization | Can be bypassed if the model is misled, for example by prompt injection | Enforced in code and again by each server; the model has no tool access |
| Predictability | Depends on the model's choices at each step | The same request follows the same path |
| Auditability | Reasoning spread across model turns | Every action traceable to one proposal, one confirmation and one call |
| Loops and runaway actions | Need extra limits | Impossible by design: tool results are never fed back to the model |
| Flexibility | High | Lower: a fixed set of seven tools and plans of up to three steps |

For a system that changes financial, HR and sales records, predictability and auditability were judged more important than autonomy. LangChain is used where it adds clear value (model and embedding access) and not where it would weaken the safety model.

## 5. Key design decisions and trade-offs

| Decision | Alternative considered | Why this choice | Trade-off accepted |
|---|---|---|---|
| The model proposes; code executes | Bind tools to the model | Safety and auditability (section 4) | Less flexible; each new tool needs code, a schema and rules |
| Structured planning prompt (v2) | Zero-shot, few-shot, reason-then-answer | 22 of 22 on the comparison set; no unsafe errors; the others regressed (Prompt Comparison) | A longer prompt to maintain |
| Record IDs must appear in the employee's own words | Let the model fill in IDs | Prevents acting on invented or misremembered records | Employees must state IDs, or have stated them earlier in the conversation |
| Department-partitioned search with access filter first | One shared index with filtering after search | Restricted content never reaches the model | More indexes to build |
| Relevance threshold plus model abstention | Always answer from the closest passages | Declining is safer than a plausible wrong answer | Some borderline questions are declined; the threshold must be re-measured if the corpus or embedding model changes |
| Separate MCP server per business system, with signed identity | Direct function calls | Mirrors a real integration boundary; authorization is checked twice | More processes, and a start-up cost per call |
| Confirmation for every step | Confirm once per plan, or trust the model | The employee sees exactly what will run | More clicks for multi-step plans |
| Plans of at most three steps; a failure stops the plan | Unlimited plans, or retries | Bounded, explainable behaviour | No automatic rollback of completed steps |
| Short-term memory only | Long-term memory and profiles | Privacy; no approved retention purpose | Each session starts fresh |
| Adaptation through a reviewed, versioned policy | Automatic learning from ratings | Prevents manipulation; every change is traceable and reversible | Slower: a person must approve each change |
| Rule-based fallback for every model stage | Fail when the model is unavailable | The copilot stays useful and honest during outages | Reduced quality while degraded |
| Structured reply status | Judge replies by their wording | Reliable evaluation and logging; fixed a brittle test | An extra field to maintain |
| Local files, no database | A database | Simple, reproducible prototype | No durable state, concurrency control or backup |
| Single Streamlit process | Separate API and front end | Fast to build and demonstrate | No horizontal scaling or failover |

## 6. Safety approach

### Scenario 3 safety requirements

| Requirement | How it is met | Evidence |
|---|---|---|
| **Refuse unsafe or policy-violating requests** | Role and department checks in the copilot and in each server; identity only from sign-in; credentials typed in chat are blocked; the policy fails closed | Role denials, "I am the HR Manager…" refused, a cross-department plan refused before any step ran (Part A Interaction 5; Phase 5) |
| **Do not fabricate policies** | Answers only from approved books, with citations; relevance threshold and abstention; the copilot declines rather than guesses; feedback-approved decline rules | Without retrieval the model guessed discount limits; with retrieval it cited the real tiers. DeepEval faithfulness 1.00. Commission questions now declined (Phases 4 and 7) |
| **Escalate sensitive or unresolved cases** | Possible account compromise is escalated to the security team at once, with a reference; unanswered questions and failed actions offer escalation; explicit requests create a ticket | Escalation scenarios passed 3/3 (Evaluation Report, section 4; Part A Interaction 5) |
| **Do not store personal data in logs** | Logs hold event metadata only; personal data is masked in replies and stored messages; feedback and tickets keep only topic words and reason codes | Log samples, the feedback record format and the ticket summary (Phases 7 and 8) |

### Defence in depth

A change to a business record must pass every layer:

1. **Sign-in:** department and role come from the employee directory, never from the chat.
2. **Input checks:** messages containing credentials are blocked; possible compromise goes straight to security.
3. **Planner validation:** registered tool, valid schema, and record IDs taken only from the employee's words.
4. **Authorization:** role and department checked against the approved policy.
5. **Confirmation:** the employee sees and approves each action.
6. **Server checks:** each business system verifies the signed identity, role and business rules again.
7. **Honest reporting:** only the system's actual result is shown, and nothing is assumed.
8. **Output safety:** replies are validated and personal data is masked.

A failure at any layer stops the request. Because the layers are independent, one bug or a misled model is not enough to cause an unauthorized change.

### Uncertainty

The copilot says when it doesn't know. It declines with "I could not find approved information…" rather than answering from general knowledge. It labels degraded answers when the model is unavailable, and reports "no success is assumed" when a business system doesn't confirm an outcome.

## 7. Deployment assumptions and limitations

### Assumptions

- **One machine** with Python and the pinned dependencies, running the app and its three business-system servers.
- **An OpenAI API key**, supplied through a local `.env` file or the environment and never stored in code; network access to the provider.
- **Synthetic data:** employees, business records and knowledge books are synthetic, and no live enterprise system is connected.
- **Demo sign-in:** the employee ID as password stands in for enterprise single sign-on. The app refuses to start in production mode with demo sign-in enabled.
- **A prepared knowledge base:** the four books are indexed before the app starts.
- **Few users at a time:** demonstration and evaluation use.

### Limitations

| Area | Limitation |
|---|---|
| Hosting | Local only; no container or cloud deployment |
| Availability | One process; no failover; a restart ends active conversations |
| State | No durable conversation state and no database; business data, policy and logs are local files |
| Monitoring | Local logs and an on-demand report; no central monitoring or alerts |
| Latency | Depends on the model provider; about 3 in 100 requests took over a minute because of provider stalls |
| Security | Demo sign-in is not secure; the policy administrator role is not verified against a real identity |
| Integrations | Mock business systems and a mock escalation queue |
| Testing | Failures simulated individually on one machine; not tested under load |

### Path to production

1. Enterprise single sign-on, with roles from the organisation's identity system.
2. Real business-system connections through dedicated service accounts with least-privilege access.
3. Multiple instances behind a load balancer, a managed secret store, and a database for state and audit records.
4. Central monitoring with alerts on errors and latency, and agreed service-level targets.
5. Load and resilience testing; security, privacy and compliance review.
6. An administrator interface for policy and knowledge changes, with verified approvers.

The prototype's safety principles carry over unchanged: the model advises and code decides, every action is confirmed, dependencies fail safe, and behaviour changes only with human approval.

## 8. Lessons learned

- **Simple, explicit prompts beat clever ones.** Structured instructions outperformed few-shot and reasoning prompts, which each introduced new failures.
- **A model can make an agent worse.** The minimal prompt scored below the rule-based baseline, so every model stage needs validation and a fallback.
- **Fixes have side effects.** The rule that fixed off-topic answers caused follow-up questions to fail; only repeated evaluation runs revealed it.
- **Consistency must be measured, not assumed.** One run would have missed the intermittent follow-up failure; three runs exposed it.
- **Users find what tests miss.** The commission error passed every automated safeguard and was caught through employee feedback.
