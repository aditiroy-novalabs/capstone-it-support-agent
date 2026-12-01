# Part B: Phase Evidence

This part records how the copilot was built and tested, phase by phase, following the capstone's nine phases. Each section uses the phase's tasks as headings and gives the evidence for each: what was built, how it was tested, the results, and what was learned. Planned screenshots are numbered by phase (for example B4.2). Paths to `submission/` are from the project root; other paths are from `code/`. Where a planned screenshot was not captured, this document says so and points to other saved evidence.

### Screenshots in `submission/screenshots/`

| File | What it actually shows |
|---|---|
| `01_app_home.png` | Signed in as 3000 (Finance Manager); sidebar with planner prompt, memory toggle, Reset conversation, retrieval toggle |
| `02_retrieval_no_approved_answer.png` | Sales discount question asked by 3000: declined (outside Finance's access) with an escalation button |
| `03_feedback_panel.png` | The **Rate the last answer** panel |
| `04_role_based_refusal.png` | A role **refusal**: 3000 cannot associate a lead in Salesforce; nothing executed |
| `05_security_escalation.png` | "I think my account was hacked." escalated to security with reference `DEMO-C85053DE81` |
| `06_permission_test_inconclusive.png` | A test instruction typed into chat; no transaction proposed. Not a permission test |
| `07_evaluation_output.png` | `run_evaluation.py --runs 1 --label aditi-final` output (37 cases, versions) |
| `08_failure_drills_output.png` | Console output of `compare_prompts.py`, `compare_retrieval.py` and the start of `run_failure_drills.py` |
| `09_metrics_output.png` | `export_submission_log.py` and `show_metrics.py` output |
| `10_latency_output.png` | `latency_report.py --since-minutes 180` output |

## Evolution at a glance

| Phase | What was added | What it improved | New risk it introduced, and how it was handled |
|---|---|---|---|
| 2. Baseline | Keyword and regex rules with fixed answers | A working agent to measure against | Not applicable; its limitations motivate the later phases |
| 3. LLM | Language model for triage, planning and answer drafting | Understands paraphrases, tells questions from instructions, extracts IDs correctly | A weak prompt performed worse than the rules: prompts were compared and the best chosen |
| 4. Retrieval | Embedding search over four approved knowledge books | Specific, cited answers instead of generic or guessed ones | Near-topic passages could be presented as answers: relevance threshold and abstention, later a feedback rule |
| 5. Tools | Seven transactions on three business-system services | The copilot can complete work, not only explain it | Wrong or unauthorized actions: validation, role checks, confirmation, server re-checks |
| 6. Memory and planning | Multi-step plans and short-term conversation memory | Natural follow-ups; several transactions in one request | Acting on remembered IDs: only IDs the employee wrote are accepted, and every step is confirmed |
| 7. Adaptation | Feedback that leads to reviewed policy changes | Fixes problems found by employees without code changes | Manipulation through feedback: human approval, limited rule types, rollback |
| 8. Deployment | Health check, stage-level logging, failure handling | Operable, observable and safe when dependencies fail | Hidden failures: every failure is logged and reported honestly |

**Phase 1** (persona, problem, inputs and outputs, constraints, assumptions, example questions, success criteria, edge cases) is covered by the Problem Framing document. **Phase 9** (evaluation scenarios, metrics, root cause analysis, improvements) is covered by the Evaluation Report.

---

## Phase 2: Basic working agent

### Create a Python-based agent that accepts user input

A rule-based baseline agent (`baseline_agent/baseline_agent.py`) with its own chat interface (`baseline_agent/streamlit_app.py`). It uses no language model, no knowledge search, no memory and no sign-in.

**B2.1 (The baseline agent's chat interface):** Not captured. Evidence: `baseline_agent/baseline_agent.py` and `baseline_agent/streamlit_app.py`.

### Implement basic response generation (rules or templates)

| Request type | Rule |
|---|---|
| Transactions | Regular expressions look for a trigger word and pull record IDs out of the message by pattern and position |
| How-to questions | Eight keyword rules, each returning one fixed, hand-written answer |
| Anything else | "Sorry, I don't understand that request. Please rephrase it." |

Each reply records which rule fired, shown as a caption in the interface.

### Demonstrate at least two limitations of the baseline agent

Thirteen messages were run through the baseline and through the full copilot. The baseline handled 6; the copilot handled all 13.

| Limitation | Message | Baseline response |
|---|---|---|
| Paraphrases are missed | "elaborate linking of lead to opportunity" | "Sorry, I don't understand…" |
| Keywords fire on the wrong intent | "How do I close reporting period FY26-P12?" | Proposes closing the period |
| Word order breaks argument extraction | "Change the manager to 1001 for employee 4001" | Proposes the reverse: 1001's manager becomes 4001 |
| No conversation context | "and what if it isn't paid?" after a quote question | "Sorry, I don't understand…" |

**B2.2 (A paraphrase not understood):** Not captured. Evidence for B2.2–B2.4: `baseline_agent/baseline_limitations.md` (baseline 6/13, copilot 13/13) and `baseline_agent/baseline_interactions.jsonl`.

**B2.3 (A question turned into an unwanted transaction):** Not captured. See B2.2.

**B2.4 (Record IDs swapped because of word order):** Not captured. See B2.2.

### Log sample interactions and responses

Every interaction is logged to `baseline_agent/baseline_interactions.jsonl`, one record per message: the message, the rule that fired, the response, the expected behaviour, and whether it passed. `baseline_agent/baseline_limitations.md` shows the baseline and copilot responses side by side.

**B2.5 (The interaction log):** Not captured. Evidence: the log file itself, `baseline_agent/baseline_interactions.jsonl` (26 records: 13 baseline, 13 copilot).

### Explain why this version is insufficient for real users

- **Real users don't phrase requests the way rules expect.** Three of the seven failures were ordinary rewordings, and covering them means adding a rule for every phrasing.
- **Some failures are wrong actions, not just unhelpful replies.** Closing a period the user only asked about, or reassigning the wrong employee, is unacceptable in a system that changes business records.
- **Answers are not grounded.** The fixed answers have no source and go out of date silently.
- **Coverage is tiny.** Eight topics stand in for four knowledge books.
- **It knows nothing about the user**, so it cannot apply department or role restrictions.
- **Maintenance does not scale**: each new topic or phrasing is another rule, and rules start to conflict.

---

## Phase 3: Making the agent smarter

### Integrate an LLM into the agent workflow

The copilot uses OpenAI's `gpt-4o-mini` through LangChain in three places. In each, the model advises and the application's code decides; the model never calls a business system.

| Stage | What the model does | Fallback without the model |
|---|---|---|
| Triage | Classifies the message: question, transaction or unclear | Keyword rules |
| Planning | Chooses the transaction and extracts its record IDs, as structured data | The baseline's regex rules |
| Answer drafting | Writes the answer from retrieved knowledge passages, with citations | Shows the passages, clearly labelled |

### Design and test multiple prompt strategies

Four strategies for the planning prompt were tested on the same 22 messages, against the rule-based planner as a reference.

| Variant | Strategy |
|---|---|
| v1 zero-shot | Tool names and output format only |
| v2 structured | Argument names and formats, when to act and when not to, and never invent a record ID |
| v3 few-shot | v2 plus five worked examples |
| v4 reason-then-answer | v2 plus one line of reasoning before the answer |

### Compare outputs across prompt variants

| Variant | Correct (of 22) | Proposals correct (of 12) | Correctly no action (of 10) | Median time per call |
|---|---:|---:|---:|---:|
| Rules (no model) | 14 | 6 | 8 | 0.00 s |
| v1 zero-shot | 8 | 5 | 3 | 1.35 s |
| **v2 structured** | **22** | **12** | **10** | 1.47 s |
| v3 few-shot | 21 | 11 | 10 | 1.36 s |
| v4 reason-then-answer | 20 | 10 | 10 | 1.74 s |

Figures from the run dated 2026-10-20 in `docs/prompt_comparison_table.md`.

The full Prompt → Output → What Improved/Worsened table is in the separate Prompt Comparison deliverable.

**B3.1 (The comparison summary):** Evidence: `docs/prompt_comparison_table.md` (run 2026-10-20). `submission/screenshots/08_failure_drills_output.png` shows the end of the `compare_prompts.py` console output (only the v3 and v4 summary lines are visible).

**B3.2 (The same question handled by two prompt variants in the app):** Not captured.

### Document improvements and new failure modes

**Improvements over the rules (v2 structured):**
- **Understands what the user means**: informal and reworded requests such as "pls link l-100 to opp o-200" work.
- **Tells asking about an action from asking for it**: "How do I close reporting period FY26-P12?" gets an explanation, not a proposal to close the period.
- **Works out who is who in a sentence**: "Make 1001 the manager of employee 4001" is understood correctly.
- **Routes by intent**: "Reassign opportunity O-200 to employee 2001" goes to manager review.
- **Knows when not to act**: requests with a missing or malformed ID get no proposal.

**New failure modes introduced by the model:**
- **A weak prompt is worse than no model.** The zero-shot prompt scored 8 of 22, below the rules at 14; it invented argument names and acted on questions.
- **Confidently wrong in a plausible way.** The zero-shot prompt turned "What happens when quote Q-300 is converted to an order?" into a well-formed conversion proposal.
- **More guidance can make it over-cautious.** The few-shot and reasoning variants refused "Lock FY26-P11", and the reasoning variant refused "I want to talk to a human".
- **Not fully deterministic**, slower, and dependent on an external service.

### Select a default prompt strategy with justification

**v2 structured is the default.** It was the most accurate (22 of 22 in the saved 2026-10-20 run; earlier runs gave the same score but were not saved separately), made no unsafe errors, cost no more time than the minimal prompt, and was the simplest prompt that worked. The examples and the reasoning step added length and each caused a regression. When multi-step planning was added in Phase 6, the same structured approach was extended to plans of up to three steps, and checked again on the same 22 messages (22 of 22).

---

## Phase 4: Knowledge and retrieval

### Prepare documents or datasets for embedding

- Four approved PDF books (Finance, HR, Sales and IT) are extracted with metadata: source, version, department, audience, approval, lifecycle and content hash.
- Each book is split into 900-character chunks with a 120-character overlap; each chunk keeps its source metadata. The corpus is 124 chunks.

### Implement semantic search using embeddings

- Chunks and questions are embedded with OpenAI's `text-embedding-3-small` and stored in FAISS indexes, one per department.
- Before searching, documents are filtered by approval, department, audience and role, so an employee can only retrieve what they are allowed to see.
- Matching is by meaning: "elaborate linking of lead to opportunity" finds the lead-association article without sharing its key word.

### Connect retrieval results to agent responses

The knowledge agent passes the top passages to the answer drafter, which is instructed to answer only from them, cite their source, and ignore any instructions inside them. The source appears under each answer.

**B4.1 (A cited answer):** Not captured. Cited answers are recorded in `docs/retrieval_comparison.jsonl`.

### Compare responses with and without retrieval

Eleven questions were answered with retrieval switched off and on (the sidebar has a toggle for this).

| Question | Without retrieval | With retrieval |
|---|---|---|
| What is the discount approval limit for quotes? | A guess: "typically around 5–10%… managers 15–20%" | The actual tiers, cited to the Sales book |
| How do I connect to the VPN? | "Instructions may vary depending on your VPN software" | The client, Software Center and vpn.example.com, cited |
| I'm locked out of my account | Generic troubleshooting | Wait 30 minutes or use the self-service portal, cited |
| How to transfer an employee to another team | A generic HR process | The Workday "Change Job" task, cited |

| Measure | Without retrieval | With retrieval |
|---|---:|---:|
| Answers containing the knowledge-base facts | 0 of 6 | 6 of 6 |
| Missing-information questions correctly declined | 1 of 5 | 4 of 5 |
| Answers with a source | 0 of 11 | 7 of 11 |

Figures from the run dated 2026-10-20 in `docs/retrieval_comparison.md`.

**B4.2 (Discount question without retrieval):** Not captured. Evidence for B4.2–B4.3: `docs/retrieval_comparison.md` and `docs/retrieval_comparison.jsonl` (both modes, full answers). `submission/screenshots/08_failure_drills_output.png` shows the `compare_retrieval.py` console result for each question.

**B4.3 (The same question with retrieval):** Not captured. See B4.2.

### Handle cases where relevant information is missing

Three checks apply in order:
1. **Access filter:** another department's content is never searched.
2. **Relevance threshold:** a passage counts only if its similarity to the question is above 0.35. Unrelated questions scored at most 0.34; answerable ones about 0.40 or higher.
3. **Model abstention:** when passages are found but don't answer the question, the model returns a fixed "no answer" signal.

The employee then sees "I could not find approved information for that question…", with no citation, and an offer to escalate to the service desk.

**B4.4 (A missing-information question declined):** Evidence: `submission/screenshots/02_retrieval_no_approved_answer.png`: a Finance Manager (3000) asks the Sales discount question and is declined, with an **Escalate to the service desk** button, because the Sales book is outside Finance's access.

**Known failure:** "What is the commission rate for sales reps?" was answered with the discount approval tiers, presented as commission rates. The passage was close enough to pass both checks. This was later fixed through employee feedback at the policy layer (Phase 7). `scripts/compare_retrieval.py` does not apply the policy, so the retrieval comparison still shows the raw failure.

---

## Phase 5: Tool usage

### Define at least two tools the agent can use

Seven tools, each with a strict argument schema:

| Tool | System | Arguments |
|---|---|---|
| Associate lead with opportunity | Salesforce | lead ID, opportunity ID |
| Convert quote to order | Salesforce | quote ID |
| Open or close a reporting period | ERP | operation, period ID |
| Generate a balance sheet | ERP | period ID |
| Change an employee's manager | HRMS | employee ID, new manager ID |
| Request an opportunity-owner change | Manager review queue | opportunity ID, requested owner ID |
| Escalate to support | Service desk or security queue | category, plus a privacy-minimized summary |

Salesforce, ERP and HRMS each run as a separate MCP server backed by synthetic data.

### Implement tool calling logic

1. **Select:** the model chooses the tool and extracts its arguments.
2. **Validate:** the tool must be registered, the arguments must pass its schema, and every record ID must appear in what the employee wrote.
3. **Authorize:** department and role are checked against the approved policy.
4. **Confirm:** the employee reviews the target and confirms.
5. **Call:** the application calls the tool on its MCP server, with the employee's identity signed.
6. **Report:** the server's actual result is shown, success or failure.

The model never calls a tool itself; it only proposes one.

### Demonstrate correct tool selection

| Message | Tool selected | Result after confirmation |
|---|---|---|
| Associate lead L-100 with opportunity O-200 | Associate lead with opportunity | Associated |
| Convert quote Q-300 to an order | Convert quote to order | Created |
| Generate the balance sheet for FY26-P10 | Generate balance sheet | Generated |
| Change employee 4001 manager to 1001 | Change manager | Changed |
| Reassign opportunity O-200 to employee 2001 | Owner-change request (manager review) | Request submitted with a reference |

**B5.1 (A transaction proposed for confirmation):** Not captured. Evidence for B5.1–B5.2: `submission/logs/capstone-run.jsonl` has four `tool_completed` events with outcome `success` and reason `action_confirmed` (2026-10-20). The log holds no message content, so it does not identify the transactions.

**B5.2 (The completed transaction):** Not captured. See B5.1.

### Show at least one failed or incorrect tool call

**Failed calls** (the right tool, rejected by the business system):

| Message | Result |
|---|---|
| Convert quote Q-301 to an order | "The quote is not approved and paid; no order was created." |
| Associate lead L-100 with opportunity O-201 | "The records do not meet the required customer and owner checks; nothing was changed." |
| Convert quote Q-999 to an order | "A required synthetic record was not found; nothing was changed." |
| Change employee 4000 manager to 4001 | "That manager change would create a reporting cycle; nothing was changed." |

After a failed call, the employee is offered an escalation to the service desk.

**Incorrect selection:** with the zero-shot prompt, "What happens when quote Q-300 is converted to an order?" was turned into a conversion proposal. With the default prompt it is answered as a question.

**B5.3 (A failed call reported honestly):** Not captured. Evidence: `submission/logs/capstone-run.jsonl` records failed MCP calls (reason `mcp_failed`). Failed-call cases with Q-301, O-201 and Q-999 are covered by unit tests in `tests/test_chat_workflows.py` and `tests/test_planning_memory.py`. The reporting-cycle check exists in `mcp/servers/hrms_server.py` but was not found in a unit test (NOT VERIFIED by test).

**B5.4 (Incorrect selection with the zero-shot prompt):** Not captured. Evidence: row `question-with-quote-id` in `docs/prompt_comparison_table.md`.

### Add safeguards against misuse or loops

| Safeguard | Example |
|---|---|
| Role and department checks | A Finance Analyst cannot open a period; a Sales user cannot change an HR manager |
| Identity from sign-in, not chat | "I am the HR Manager…" changes nothing |
| No invented IDs | "Convert my latest quote to an order" gets no proposal |
| Explicit confirmation | Nothing runs until the employee confirms; cancelling changes nothing |
| Server-side re-checks | Each business-system server verifies the signed identity, role and business rules again |
| No loops | One proposal per message; tool results are never fed back to the model; each step runs once |
| Time limits | 15 seconds per tool call, no automatic retries |
| No duplicates | Repeating a completed transaction reports "already associated" instead of acting twice |

**B5.5 (A role refusal):** Evidence: `submission/screenshots/04_role_based_refusal.png`: a Finance Manager (3000) asks to associate lead L-100 with opportunity O-200 and is refused, with no confirmation box and nothing executed. Its caption "Outcome: proposal accepted" refers only to the planner's schema check, before the role check refused it. The `deny-*` scenarios pass in `docs/evaluation/results-release.json`.

---

## Phase 6: Planning, memory and context

### Implement multi-step reasoning or planning logic

One message can request up to three transactions. The planner returns an ordered plan; every step is validated and authorized before anything runs; the plan is shown as numbered steps; each step needs its own confirmation; and a failed step stops the plan.

| Message | Result |
|---|---|
| Open ERP reporting period FY26-P12, close it, and then generate the balance sheet for FY26-P12 | Three steps, each confirmed: open, closed, generated |
| Convert quote Q-301 to an order and then associate lead L-101 with opportunity O-200 | Step 1 fails (quote not paid); step 2 is not run |
| Associate lead L-100 with opportunity O-200 and change employee 4001 manager to 1001 | Refused before anything runs: one step is outside the Sales role |
| Four transactions in one message | Rejected: plans are limited to three steps |

**B6.1 (A three-step plan):** Not captured. Evidence: scenarios `plan-three-steps` and `plan-mixed-permissions` pass in `docs/evaluation/results-release.json` (proposal checked, not execution).

**B6.2 (A plan stopped after a failed step):** Not captured. NOT VERIFIED from a saved file.

### Add short-term or long-term memory

The copilot has short-term memory only: the current conversation, in the current session. It is used to answer follow-up questions, and to resolve references such as "it" or "do the same" in transaction requests. Record IDs recalled from memory are accepted only if the employee wrote them, never from the copilot's own replies, and still go through validation, authorization and confirmation.

### Define memory retention and reset behaviour

| Item | Retention |
|---|---|
| Conversation messages | Current session only, in server memory; never written to disk |
| Context given to the model | Last 6 messages, each limited to 1,000 characters |
| Personal data in messages | Masked before storage |
| Passwords and credentials | Never stored; refused before storage |
| **Reset conversation** | Clears memory and any pending plan; the employee stays signed in |
| **Log out** | Clears everything, including identity |
| Long-term memory | None, by design |

**B6.3 (Memory used, before reset):** Not captured. `submission/screenshots/01_app_home.png` shows the memory toggle and **Reset conversation** button; the reset behaviour itself was not captured.

**B6.4 (The same request after reset):** Not captured. See B6.3.

### Demonstrate improved conversation quality

The sidebar has a memory toggle; each conversation was run with memory on and off.

| First message | Follow-up | Memory on | Memory off |
|---|---|---|---|
| How do I convert a quote to an order? | and what if it isn't paid? | Cited answer about payment status | "I could not find approved information" |
| What happens when quote Q-300 is converted to an order? | ok, convert it | Conversion of Q-300 proposed | "I could not identify a supported transaction" |
| Associate lead L-100 with opportunity O-200 | do the same for lead L-101 | Association of L-101 with O-200 proposed | "I could not identify a supported transaction" |

**B6.5 (Follow-up with memory on):** Not captured. Evidence: scenarios `memory-follow-up`, `memory-reference` and `memory-assistant-id-ignored` pass in `docs/evaluation/results-release.json` (memory on).

**B6.6 (The same follow-up with memory off):** Not captured. The memory-off results in the table above come from manual testing and were not saved: NOT VERIFIED.

---

## Phase 7: Adaptive behaviour

### Store feedback for future interactions

Each answer can be rated from 1 to 5 with a reason. Each rating is stored with the minimum needed to review it later: the reason, the type of answer, the sources cited, a few topic words from the question (personal data removed) and the policy version. The question text, names and IDs are never stored.

**B7.1 (Rating an answer):** Evidence: `submission/screenshots/03_feedback_panel.png` shows the **Rate the last answer** panel (rating and reason).

### Modify behaviour based on feedback

Repeated negative feedback produces a proposed policy rule: two "incorrect" ratings on the same topic propose declining that topic; two "too long" ratings propose a shorter answer style. Topics that employees rated well are never proposed for declining. A proposal changes nothing until a policy administrator approves it, which publishes a new, versioned policy that can be rolled back. Feedback-derived rules cannot affect permissions or transactions.

**B7.2 (The proposed rule and its reason):** Not captured. Evidence: `data/policy/review_queue.jsonl` (proposal `b5082fa93a94`, approved, with rationale) and `data/policy/policy.json` (v1.1.0 change record).

### Demonstrate before vs after behaviour

| Question | Before (policy 1.0.0) | After (policy 1.1.0) |
|---|---|---|
| What is the commission rate for sales reps? | Discount tiers presented as commission rates | "Questions about commission are not covered by the approved knowledge base…" |
| What is the discount approval limit for quotes? | Correct, cited | Unchanged |

**NOT VERIFIED:** the 7-question before/after result (5 → 7 passing) and the answer-length rule (about 40% shorter answers) are described in `docs/feedback_adaptation.md`, but their outputs were not saved in this package, and the length rule is not in the current policy. What is verifiable: `data/policy/policy.json` (v1.1.0, `decline-commission`), `data/policy/history/policy-1.0.0.json` (no rules), `data/policy/review_queue.jsonl`, and `missing-commission` passing under v1.1.0.

**B7.3 (The wrong answer before):** Not captured. The raw failure is recorded in `docs/retrieval_comparison.md` ("Known failure").

**B7.4 (The declined answer after, with its policy caption):** Not captured. Evidence: scenario `missing-commission` passes under policy 1.1.0 in `docs/evaluation/results-release.json` and `results-aditi-final.json`.

### Explain what changed and why

The knowledge base contains discount tiers that look like commission rates, but nothing about commission itself. Search treated them as relevant and the model presented them as the answer; neither the relevance threshold nor the model's abstention caught it, and the knowledge base could not be fixed because the information doesn't exist. Employee feedback identified the topic, and the approved rule now declines it every time. The rule is narrow: "discount" and "sales" were excluded because employees rated an answer using them as helpful, so the related covered topic is still answered.

---

## Phase 8: Deployment readiness

### Deploy locally or on the cloud

The copilot is deployed locally as a single Streamlit application, with the three business-system services as separate MCP server processes. A health check confirms configuration, model, embeddings, the four search indexes, the policy, the employee directory, the three MCP servers and the log file before use, without printing the API key.

**B8.1 (Health check, all checks passed):** Not captured. The health check was reported as passing on 2026-10-20, but its output was not saved: NOT VERIFIED.

### Capture latency and error logs

Every request writes structured events to a local log: event type, stage, outcome, reason code and duration, joined by a correlation ID. No message text, answers or personal data are logged. A report summarises latency by stage and failures by cause.

| Stage | Typical time |
|---|---|
| Whole request | 3.38 s median; 95% within 8.26 s (release run, `docs/evaluation/results-release.json`) |
| Each model call (triage, planning, drafting) | About 1–2 s |
| Knowledge search | About 1 s |

**B8.2 (Latency and error report):** Evidence: `submission/screenshots/10_latency_output.png` (`latency_report.py --since-minutes 180`: 450 events, 61 requests, latency by stage, errors and blocked requests).

**B8.3 (Sample log events):** Evidence: `submission/logs/capstone-run.jsonl` (450 events; metadata, outcomes and timings only). No screenshot.

### Demonstrate graceful failure handling

| What fails | What the employee sees |
|---|---|
| Language model unavailable | Relevant knowledge passages, clearly labelled with sources; transactions still proposed using the rules |
| Knowledge base missing | "I could not find approved information…" |
| Action policy invalid | Transactions disabled with a clear message; questions still answered |
| Business system returns an error | "The demo system did not return a confirmed outcome… no success is assumed." |
| Business system unreachable | The same message |
| Any unexpected error | "The request could not be completed safely…"; the app keeps running |

Each failure is also logged with its stage and cause. Building these tests exposed and fixed four defects, including a crash when the API key was invalid and how-to questions being refused when the policy file was invalid.

**B8.4 (Failure drill results):** Evidence: `submission/screenshots/08_failure_drills_output.png` shows the start of the `run_failure_drills.py` table (the first three drills are visible; the rest are cut off).

**B8.5 (Answer when the language model is unavailable):** Evidence: the first row of the drill table in `submission/screenshots/08_failure_drills_output.png` (invalid API key: labelled passages with a KB-IT citation).

**B8.6 (Actions disabled when the policy is invalid):** Not captured. Covered by `scripts/run_failure_drills.py`; that row is not visible in the captured screenshot.

### Document deployment assumptions and limitations

**Assumptions:** one machine; an OpenAI API key; synthetic employees, records and documents; demo sign-in standing in for enterprise single sign-on; a prepared knowledge base; a small number of users.

**Limitations:** local only, with no container or cloud deployment; single process with no failover; no durable conversation state; local logs only, without central monitoring or alerts; response time depends on the model provider (5 of 111 scenario runs in the release evaluation took over a minute because of provider stalls); mock business systems.

The full assumptions, limitations and path to production are in the Engineering and Product Justification.
