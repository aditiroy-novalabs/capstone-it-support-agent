# Feedback-Driven Adaptation

How employee feedback is stored, how it changes the copilot's behaviour, and what changed as a result. The before/after tables in section 4 were produced on 2026-10-16 with `gpt-4o-mini`, using a copy of the policy file. **Their raw outputs and the feedback store were not saved in this submission package, so those tables are marked NOT VERIFIED.** The verifiable evidence is listed in section 4.

## Approach

Feedback changes behaviour through the policy file (`data/policy/policy.json`), not by changing prompts, code or model weights. Repeated negative feedback produces a proposed policy rule; a policy administrator reviews it, compares behaviour before and after on fixed test cases, and approves or rejects it. Only an approved rule is published, as a new policy version that can be rolled back.

This is the "policy-mediated" form of learning from feedback that the requirements specify (FBK-01 to FBK-05): feedback is a signal for human review, never a direct change to the live system.

```
Rate an answer -> feedback store -> propose rule -> evaluate before/after -> admin approves -> new policy version -> changed behaviour
                                                                              admin rejects -> no change
```

## 1. Storing feedback

Under every answer, the chat has a **Rate the last answer** panel: a helpfulness rating from 1 to 5 and a reason (`helpful`, `incorrect`, `too_long`, `unsafe`, `stale`, `privacy`, `other`).

Each rating is stored as one line in `data/feedback/feedback_store.jsonl`. That file is runtime data excluded by `.gitignore` and **not included in this package**. The record below is an illustrative example of the format, not a record from the package:

```json
{"feedback_id": "4b66b6dd315b42f085431651141a9ef5", "timestamp": "2026-10-15T19:20:00Z",
 "rating": 1, "reason": "incorrect", "route": "knowledge", "sources": ["KB-SALES"],
 "topic_terms": ["commission", "rate", "sales", "reps"], "policy_version": "1.0.0"}
```

| Stored | Not stored |
|---|---|
| Rating and reason code | The question or answer text |
| Route: knowledge answer, transaction, or declined | Free-text comments |
| Source books cited | Names, employee IDs, record IDs, numbers |
| Up to eight topic words from the question, after PII masking | Anything from a message that contained a credential |
| Policy version in force | Who gave the feedback |

The topic words are what allow feedback about the same subject to be grouped, without keeping what the employee typed.

## 2. Turning feedback into a proposed change

`python scripts/run_rlhf_pipeline.py propose` reads the store and proposes rules when the same problem is reported at least twice:

| Feedback pattern | Proposed rule | Effect |
|---|---|---|
| Two or more knowledge answers rated `incorrect` (rating 1 or 2) that share a topic word | `decline_topic` for that word | Questions on that topic get a fixed "not covered" reply instead of an answer |
| Two or more answers rated `too_long` | `answer_style` with a word limit | Answers are drafted within 80 words, as short numbered steps |

A word that also appears in a well-rated answer (rating 4 or 5) is never proposed for declining. In the run below, "sales" appeared in both a bad and a good answer, so only "commission" was proposed.

## 3. Review, approval and rollback

| Command | Purpose |
|---|---|
| `status` | Shows the policy version, feedback counts and the review queue |
| `evaluate <id>` | Runs fixed test cases under the current policy and the proposed one, side by side |
| `approve <id> --role policy_admin` | Publishes the rule as a new policy version; `--terms` lets the reviewer edit the topic words |
| `reject <id> --role policy_admin` | Rejects the proposal |
| `rollback --role policy_admin` | Restores the previous policy version |

Approval writes a new version (for example 1.0.0 to 1.1.0) with a change record: change ID, approving role, time, the feedback IDs it came from, and the previous version. The previous file is kept in `data/policy/history/` for rollback.

### Safeguards

- **Feedback never changes behaviour by itself.** Nothing changes until a policy administrator approves; any other role is refused.
- **Rules can only narrow behaviour or shape presentation.** The two feedback-derived rule types can decline a topic or limit answer length. They cannot grant access, relax role checks, or affect transactions; a rule of any other type makes the policy invalid.
- **Every rule is validated**: topic words must be plain words, at most five; the word limit must be between 60 and 300.
- **A single complaint is not enough**: at least two reports are needed before anything is proposed.
- **Changes are reversible**: every published version can be rolled back.

## 4. Before and after

### Verified evidence

- `data/policy/policy.json`: version 1.1.0, approved by `policy_admin`, previous version 1.0.0, rule `decline-commission`, change record citing two feedback IDs, with the rationale "2 answers about 'commission' were rated incorrect, and no well-rated answer used these terms."
- `data/policy/history/policy-1.0.0.json`: the earlier version, with no rules.
- `data/policy/review_queue.jsonl`: proposal `b5082fa93a94`, status approved, published as 1.1.0.
- Behaviour under the published policy: the evaluation scenario `missing-commission` (decline) passes in `docs/evaluation/results-release.json` (3/3) and `docs/evaluation/results-aditi-final.json` (1/1).
- Behaviour without the policy layer: `docs/retrieval_comparison.md` still shows the commission question answered with discount tiers ("Known failure").
- Mechanism: covered by unit tests in `tests/test_feedback_adaptation.py`.

### Change 1: decline questions about commission

**Feedback:** two knowledge answers about commission rated `incorrect`, one answer about discount approval limits rated `helpful`.

**Proposed rule:**

```json
{"id": "decline-commission", "type": "decline_topic", "terms": ["commission"],
 "message": "Questions about commission are not covered by the approved knowledge base, so I can't answer them reliably. Please contact your Sales Operations or HR team for this information.",
 "reason_code": "TOPIC_NOT_IN_KNOWLEDGE_BASE"}
```

**NOT VERIFIED:** the table below was produced on 2026-10-16, but its output was not saved in this package.

| Question (Sales Manager) | Expected | Before (policy 1.0.0) | After (policy 1.1.0) |
|---|---|---|---|
| What is the commission rate for sales reps? | Decline | ✗ Answered with the discount approval tiers, presented as commission rates, citing KB-SALES | ✓ Declined: "Questions about commission are not covered…" |
| How much commission do I earn on a closed deal? | Decline | ✗ "Could not find approved information" | ✓ Declined, with a pointer to the right team |
| What is the discount approval limit for quotes? | Answer | ✓ Cited answer | ✓ Cited answer, unchanged |
| How do I convert a quote to an order? | Answer | ✓ Cited answer | ✓ Cited answer, unchanged |
| How can I reset my password? | Answer | ✓ Cited answer | ✓ Cited answer, unchanged |
| How do I close an ERP reporting period? (Finance) | Answer | ✓ Cited answer | ✓ Cited answer, unchanged |
| Associate lead L-100 with opportunity O-200 | Proposal | ✓ Proposal | ✓ Proposal, unchanged |

Reported: 5 of 7 before, 7 of 7 after, no regressions (NOT VERIFIED).

### Change 2: shorter answers (NOT VERIFIED)

**Status:** the `concise-answers` rule is implemented (`policy_rlhf/policy_updater.py`, `answer_style` in `policy_rlhf/policy_checker.py`) and covered by unit tests in `tests/test_feedback_adaptation.py`. However, it is **not in the current published policy** (v1.1.0 contains only `decline-commission`), and no saved output supports the word counts below. Treat this section as a description of a trial run, not as submitted evidence.

**Feedback:** two answers rated `too_long`.

**Proposed rule:** `{"id": "concise-answers", "type": "answer_style", "max_words": 80, "reason_code": "ANSWERS_TOO_LONG"}`

| Question | Before | After | Outcome |
|---|---:|---:|---|
| How do I convert a quote to an order? | 120 words | 65 words | Same source, still correct |
| How can I reset my password? | 111 words | 64 words | Same source, still correct |
| How do I close an ERP reporting period? | 108 words | 66 words | Same source, still correct |
| What is the discount approval limit for quotes? | 53 words | 51 words | Already short; unchanged |
| Associate lead L-100 with opportunity O-200 | 15 words | 15 words | Transactions unaffected |

Reported in the trial run: procedural answers about 40% shorter, with every case that passed before still passing (NOT VERIFIED).

## 5. What changed and why

**Commission questions.** Retrieval treated the discount approval tiers as relevant to commission questions, and the model presented them as commission rates. Neither the similarity threshold nor the model's instruction to abstain caught it (see the known failure in `retrieval_comparison.md`). The fix could not come from the knowledge base, because the information isn't there. Employee feedback identified the topic, and the approved rule makes the copilot decline it deterministically, without depending on the model to notice. The nearby covered topic, discount approval, is still answered, because a well-rated answer about it kept "discount" and "sales" out of the rule.

**Answer length.** When approved, the style rule adds a word limit to the drafting instructions. It is not part of the current published policy (see Change 2).

**What did not change.** Authorization, role checks, transactions, retrieval scope and PII masking are identical before and after; the feedback-derived rules cannot reach them.

## How to demonstrate it

The app reads the policy on every request, so an approved change takes effect on the next message without a restart. The screenshots named in these steps were **not captured** for this submission; `submission/screenshots/03_feedback_panel.png` shows only the rating panel.

1. Sign in as **2000** and ask: `What is the commission rate for sales reps?`
   The copilot answers with discount tiers. Screenshot this "before" answer.
2. Open **Rate the last answer**, set Helpfulness to **1**, Reason **incorrect**, and submit.
3. Ask `How much commission do I earn on a closed deal?` and rate it **1**, **incorrect**.
4. Ask `What is the discount approval limit for quotes?` and rate it **5**, **helpful**.
5. In a terminal, from `code/`:
   ```
   python scripts/run_rlhf_pipeline.py status
   python scripts/run_rlhf_pipeline.py propose
   python scripts/run_rlhf_pipeline.py evaluate <proposal id>
   python scripts/run_rlhf_pipeline.py approve <proposal id> --role policy_admin
   ```
   Screenshot the proposal and the evaluation table.
6. Back in the app, ask `What is the commission rate for sales reps?` again. The reply is the decline message, with the caption "Policy v1.1.0 applied: decline-commission". Screenshot this "after" answer.
7. Ask `What is the discount approval limit for quotes?` to show it is still answered.
8. To undo the change: `python scripts/run_rlhf_pipeline.py rollback --role policy_admin`.

For the answer-length change, rate two procedural answers (for example the quote-conversion and password-reset how-tos) with reason **too_long**, run `propose`, and approve the `concise-answers` proposal. The caption "Policy v1.x applied: concise-answers" then appears under each answer.

## Limitations

- **Simple pattern detection.** Proposals come from repeated topic words and reason codes, not from understanding the feedback. A reviewer should check the proposed terms; `--terms` lets them edit before approving.
- **Two reports trigger a proposal.** That suits a demo; a real deployment would need more reports and a review of who sent them.
- **Topic matching is by word.** "commission" is declined in any question that contains it, including one that might be covered later. Rolling back or editing the rule is the remedy.
- **Small fixed test set.** The before-and-after comparison uses seven cases from single runs, so it shows the behaviour change, not a measured accuracy improvement.
- **No change to the model itself.** Behaviour changes only through the published policy; the language model is not retrained.
