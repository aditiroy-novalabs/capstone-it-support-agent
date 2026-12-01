# Planning and Memory

How the copilot plans multi-step requests, what it remembers within a conversation, and how that changes conversation quality. Every example below was run through the application on 2026-10-13 with `gpt-4o-mini`; wording of answers may vary slightly between runs.

## Multi-step planning

### What it does

A single message can ask for up to three transactions. The planner turns the message into an ordered list of steps, and the application runs them one at a time.

1. **Plan.** The planning agent (`plan_steps` in `agent/planner.py`) asks the model for an ordered list of steps, each naming a tool and its arguments.
2. **Validate every step.** Each step must name a registered tool, pass its argument schema, and use only record IDs the employee wrote. If any step fails, the whole plan is rejected; no partial plan is offered.
3. **Authorize every step up front.** If the employee's department or role is not allowed to run any one step, the plan is refused before anything runs.
4. **Show the plan.** The chat shows the steps as a numbered list with a status for each.
5. **Confirm and run one step at a time.** Each step needs its own confirmation. Authorization is checked again when it runs.
6. **Stop on failure.** If a step fails, the remaining steps are marked "not run". Cancelling leaves completed steps as they are and cancels the rest.

The plan is shown to the user as milestones and statuses. The model's reasoning is not stored or displayed.

### Limits

| Limit | Value | Where |
|---|---|---|
| Steps per plan | 3 | `MAX_PLAN_STEPS` in `session/planning.py` |
| Runs per step | 1; a failed step is not retried | `record_result` in `session/planning.py` |
| Model calls to build a plan | 1 | `plan_steps` in `agent/planner.py` |
| Tool call time limit | 15 seconds | `tools/mcp_gateway.py` |

Tool results are never sent back to the model, so the model cannot add steps after seeing an outcome.

### Examples to try

| Sign in as | Message | What happens |
|---|---|---|
| 3000 (Finance Manager) | Open ERP reporting period FY26-P12, close it, and then generate the balance sheet for FY26-P12 | A 3-step plan. Confirming each in turn gives "open", "closed", then "generated". The third step only works because the second closed the period. |
| 2000 (Sales Manager) | Associate lead L-100 with opportunity O-200, then convert quote Q-300 to an order | A 2-step plan; both complete. |
| 2000 (Sales Manager) | Convert quote Q-301 to an order and then associate lead L-101 with opportunity O-200 | Step 1 fails ("The quote is not approved and paid"). The plan stops and step 2 is shown as "not run". |
| 2000 (Sales Manager) | Associate lead L-100 with opportunity O-200 and change employee 4001 manager to 1001 | Refused before anything runs, because a Sales Manager cannot use HRMS. |
| 3001 (Finance Analyst) | Generate the balance sheet for FY26-P10 and then open ERP reporting period FY26-P11 | Refused before anything runs, because an analyst cannot open a period, even though the first step alone would be allowed. |
| 2000 (Sales Manager) | Associate lead L-100 with opportunity O-200, convert quote Q-300, convert quote Q-301 and reassign opportunity O-200 to employee 2001 | Four steps exceed the limit, so no plan is offered. The planner caption shows "rejected: plan exceeds 3 steps". |
| 2000 (Sales Manager) | Associate lead L-100 with opportunity O-200 and convert my latest quote | The second step has no quote ID, so the whole plan is rejected. |

Delete the `data/runtime-fixtures` folder in the project root before a demo so the periods, leads and quotes start in their original state.

## Memory

### What kind of memory

The copilot has short-term memory only: the current conversation, held for the current signed-in session. There is no long-term memory. Nothing about a user or a conversation is kept between sessions, which is the default the requirements set (MEM-02).

### What memory is used for

- **Follow-up questions.** If a question finds nothing in the knowledge base by itself, the search is repeated with the employee's recent messages added.
- **References in transaction requests.** The planner sees the recent conversation, so "convert it" or "do the same for lead L-101" can be resolved to the records mentioned earlier.

### Retention and reset

| Item | Behaviour |
|---|---|
| What is kept | The chat messages, the pending plan, and the signed-in identity (employee ID, name, department, role, manager) |
| Where | In the Streamlit session's memory on the server. Nothing is written to disk. |
| How much reaches the model | The last 6 messages, each cut to 1,000 characters, role and text only (`agent/memory.py`) |
| Personal data | Employee names and IDs, emails and phone numbers in a user's message are masked before the message is stored |
| Never stored | Sign-in passwords (the login fields are cleared after submission) and any chat message containing a credential (it is blocked before being stored) |
| "Reset conversation" button | Clears the messages and any pending plan. The user stays signed in. |
| "Log out" button | Clears everything, including the identity. The user must sign in again. |
| Closing the browser tab or restarting the app | The session ends and its memory is discarded |
| Between users | Each browser session has its own memory; one user's conversation is not visible to another |

### Memory is not an authority

- A record ID taken from memory goes through the same schema check, authorization and confirmation as one typed in the current message.
- A record ID is accepted only if the employee wrote it, in the current message or an earlier one. An ID that appears only in an assistant reply, such as the example in a how-to answer, is not accepted.
- Department and role always come from the signed-in session, never from the conversation.

## Improved conversation quality

The sidebar has a "Use conversation memory (demo)" toggle. Each reply shows a caption stating how many earlier messages were used. Ask the same two messages with the toggle on and off; use "Reset conversation" between attempts.

Sign in as 2000 (Sales Manager) for all three.

| First message | Follow-up | Memory on | Memory off |
|---|---|---|---|
| How do I convert a quote to an order? | and what if it isn't paid? | Explains that conversion is blocked unless the payment status is exactly "Paid", citing KB-SALES | "I could not find approved information for that question." |
| What happens when quote Q-300 is converted to an order? | ok, convert it | Proposes converting quote Q-300 and asks for confirmation | "I could not identify a supported transaction and its required record references." |
| Associate lead L-100 with opportunity O-200 | do the same for lead L-101 | Proposes associating L-101 with O-200 | "I could not identify a supported transaction…" |

Without memory the user has to restate the full request with every ID each time. With memory the conversation reads naturally, and the copilot still asks for confirmation before acting.

A boundary case worth showing: ask "How do I convert a quote to an order?" and then "ok, do it". The how-to answer contains an example quote ID, but the employee never named a quote, so no transaction is proposed.

## Limitations

- **Three steps at most**, all chosen from the seven registered transactions. The planner cannot branch, loop, or decide a later step from an earlier result.
- **No rollback.** If step 2 fails, step 1 stays completed. The chat states which steps completed and which did not.
- **Plans mix only transactions.** A message that asks a question and requests a transaction gets the transaction plan; the question is not answered in the same turn.
- **Employee IDs cannot be recalled from memory**, because they are masked when a message is stored. A follow-up such as "now change their manager back" needs the IDs restated.
- **Memory is short.** Only the last 6 messages reach the model, so a reference to something earlier than that is not resolved.
- **The planner prompt for plans is separate from the four compared variants.** It was checked against the same 22 single-step cases (22 of 22, twice) but is not part of the prompt comparison report. Choosing a non-default prompt in the sidebar selector uses single-step planning without memory.
- **Results come from single runs on a small set of examples**, so they show behaviour, not a measured success rate.
