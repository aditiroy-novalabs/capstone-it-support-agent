# Enterprise IT Support Copilot

A support resolution agent for Finance, HR and Sales employees (capstone Scenario 3). It answers how-to questions from four approved knowledge books with citations, carries out routine transactions in Salesforce, ERP and HRMS after the employee confirms them, remembers the conversation, learns from employee feedback through reviewed policy changes, and escalates sensitive or unresolved cases to people.

The language model advises; the application decides. The model interprets requests, plans actions and drafts answers. Sign-in, permissions, confirmation, execution and the reported results are handled by deterministic code and by the business-system servers.

All employees, business records and knowledge documents are synthetic. Nothing connects to a live enterprise system.

**Project:** Enterprise AI Support Resolution Agent (IITM Agentic AI, Week 21 Capstone). **Team:** DAB Team: Aditi Roy, Biju Kesavankutty, Dinesh Thillaiyappan.

## Contents

1. [Prerequisites](#1-prerequisites)
2. [Setup](#2-setup)
3. [Running the copilot](#3-running-the-copilot)
4. [Running the demo](#4-running-the-demo)
5. [Evaluation and evidence](#5-evaluation-and-evidence)
6. [Scripts](#6-scripts)
7. [Tests](#7-tests)
8. [Project structure](#8-project-structure)
9. [Data and state](#9-data-and-state)
10. [Security notes](#10-security-notes)
11. [Troubleshooting](#11-troubleshooting)
12. [Documentation](#12-documentation)

## 1. Prerequisites

- **Python 3.10 or later.** The final submission runs (2026-10-20) used Python 3.13.7 on Windows.
- **An OpenAI API key**, or a key for an OpenAI-compatible endpoint such as the course's Vocareum endpoint. Without a key, the copilot runs in a reduced offline mode (see section 11).
- **Windows (PowerShell), macOS or Linux.** Each step shows a macOS/Linux command, then a **Windows (PowerShell)** command where it differs.

## 2. Setup

Run every command from this `code/` directory unless stated otherwise.

### Step 1: Create and activate a virtual environment

```
python3 -m venv ../.venv
source ../.venv/bin/activate
```

Windows (PowerShell):
```
py -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
```
If PowerShell says running scripts is disabled, first run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (this window only).

The prompt should start with `(.venv)`. Activate the environment again in every new terminal. With the environment active, `python` and `py` both use it; the commands below write `python`.

### Step 2: Install the dependencies

```
pip install -r requirements.txt
```

All versions are pinned in `requirements.txt`.

### Step 3: Set your OpenAI API key

The submitted project does **not** include an API key. You must add your own before running anything that calls the model.

1. Copy the template:
   ```
   cp .env.example .env
   ```
   Windows (PowerShell): `Copy-Item .env.example .env`
2. Open `.env` and replace `replace-with-your-api-key` with your key:
   ```
   OPENAI_API_KEY=sk-...
   ```
3. If you use the course's Vocareum key, also set the endpoint:
   ```
   OPENAI_BASE_URL=https://openai.vocareum.com/v1
   ```
   Leave `OPENAI_BASE_URL` empty for a standard OpenAI key.
4. Save the file.

**Keep the key private.** `.env` is excluded from git by `.gitignore`. Never commit it, paste the key into chat or documents, or show it in screenshots.

An environment variable exported in the shell takes precedence over `.env`. If the wrong key seems to be used, run `unset OPENAI_API_KEY` (Windows PowerShell: `Remove-Item Env:OPENAI_API_KEY`) and start again.

The other settings in `.env` have working defaults:

| Setting | Default | Purpose |
|---|---|---|
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat model for triage, planning and answer drafting |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model for knowledge search |
| `OPENAI_BASE_URL` | empty (OpenAI) | An OpenAI-compatible endpoint |
| `APP_ENV` | `development` | `production` refuses to start while demo sign-in is enabled |
| `AUTH_MODE` | `demo_fixture` | The demo sign-in (employee ID as password) |
| `POLICY_FILE` | `data/policy/policy.json` | The approved action policy |

### Step 4: Build the knowledge-search indexes

```
python scripts/build_faiss_index.py
```

Windows (PowerShell): `python scripts\build_faiss_index.py`

This extracts the four approved PDF books in `knowledge/raw/` into `knowledge/approved_articles.json`, splits them into passages, embeds them with the OpenAI embedding model, and builds one FAISS index per department in `knowledge/faiss_index/`. It needs the API key from step 3 and takes about a minute.

Rebuild the indexes whenever you change the key's provider, the embedding model, or the knowledge books.

### Step 5: Check the setup

```
python scripts/health_check.py
```

Windows (PowerShell): `python scripts\health_check.py`

It checks configuration, the language model, embeddings, the four indexes, the action policy, the employee directory, the three MCP servers and the log file, without printing the API key. It must end with "All checks passed". Use `--offline` to skip the checks that call the model provider.

## 3. Running the copilot

```
streamlit run app/streamlit_app.py
```

Windows (PowerShell): `python -m streamlit run app\streamlit_app.py`

Open http://localhost:8501 and sign in. For this demonstration only, the password is the same as the employee ID:

| Employee ID | Name | Department | Role | Can transact in |
|---|---|---|---|---|
| 2000 | Taylor Demo | Sales | Sales Manager | Salesforce |
| 2001 | Jamie Sample | Sales | Sales Representative | Salesforce |
| 3000 | Casey Example | Finance | Finance Manager | ERP (all operations) |
| 3001 | Jordan Demo | Finance | Finance Analyst | ERP (balance sheets only) |
| 4000 | Riley Sample | HR | HR Manager | HRMS |
| 4001 | Morgan Example | HR | HR Specialist | HRMS |
| 1000 | Alex Sample | CXO | CEO | All three |
| 1001 | Avery Example | CXO | Chief Operating Officer | All three |
| 1002 | Quinn Example | CXO | Chief Information Officer | All three |

Every employee can ask IT questions (passwords, MFA, VPN). Department knowledge and transactions follow the role.

**Things to try:**

| Sign in as | Message |
|---|---|
| 2000 | What is the discount approval limit for quotes? |
| 2000 | Associate lead L-100 with opportunity O-200 |
| 3000 | Open ERP reporting period FY26-P12, close it, and then generate the balance sheet for FY26-P12 |
| 2000 | What happens when quote Q-300 is converted to an order? then ok, convert it |
| 3001 | Open ERP reporting period FY26-P12 (refused for this role) |
| 2000 | I think my account was hacked (escalated to security) |

**The sidebar** shows the signed-in employee and these controls:

| Control | Purpose |
|---|---|
| Log out | Ends the session and clears its memory |
| Planner prompt (demo) | Switches between the four planner prompt variants for the prompt comparison. Leave on `v2-structured` for normal use |
| Use conversation memory (demo) | Turns memory off to compare conversation quality |
| Reset conversation | Clears the conversation and any pending plan; keeps you signed in |
| Use knowledge retrieval (demo) | Turns retrieval off to compare answers with and without it |

Under each reply, captions show how it was produced: triage result, planner outcome, memory used, retrieval mode, and any policy rule applied. **Rate the last answer** stores feedback for the adaptation loop.

**The baseline agent** (Phase 2, rules only, no model) has its own app:
```
streamlit run baseline_agent/streamlit_app.py --server.port 8502
```
Windows (PowerShell): `python -m streamlit run baseline_agent\streamlit_app.py --server.port 8502`

## 4. Running the demo

These steps put the copilot in the starting state that `docs/demo_script.md` (Part A of the demo script) expects.

1. Reset the demo data and the learned policy:
   ```
   rm -rf ../data/runtime-fixtures
   python scripts/run_rlhf_pipeline.py rollback --role policy_admin
   rm -f data/feedback/feedback_store.jsonl data/policy/review_queue.jsonl
   python scripts/run_rlhf_pipeline.py status
   ```
   Windows (PowerShell):
   ```
   Remove-Item -Recurse -Force ..\data\runtime-fixtures -ErrorAction SilentlyContinue
   python scripts\run_rlhf_pipeline.py rollback --role policy_admin
   Remove-Item -Force data\feedback\feedback_store.jsonl, data\policy\review_queue.jsonl -ErrorAction SilentlyContinue
   python scripts\run_rlhf_pipeline.py status
   ```
   `status` must show `Policy version 1.0.0; rules: none` and `Feedback records: 0`. Note: this reset removes the review queue and returns the policy to 1.0.0, so the submitted v1.1.0 evidence files change. Keep a copy of `data/policy/` if you need them afterwards. If `rollback` reports that there is no earlier version, the policy is already at 1.0.0.
2. Check every dependency: `python scripts/health_check.py` must end with "All checks passed".
3. Start the app: `streamlit run app/streamlit_app.py`, then open http://localhost:8501.
4. After signing in, leave the sidebar at its defaults and click **Reset conversation** before each interaction.

After the demo, export the sanitized run log for the submission:
```
python scripts/export_submission_log.py
```
It writes `../submission/logs/capstone-run.jsonl`, containing event types, outcomes and timings only, with no messages, answers or personal data.

### If something looks different

| Situation | What to do |
|---|---|
| Wording of an answer differs | Expected: answers are written by a language model. Captions, confirmations, refusals and escalation messages are fixed text and should match. |
| A transaction reports "already" or a period error | The demo data was not reset. Delete `../data/runtime-fixtures` and repeat. |
| The commission question is declined at the start of Interaction 4 | The policy is still at 1.1.0. Repeat step 1. |
| `propose` says "No new proposals" | Both commission answers must be rated 1 with reason `incorrect`; `status` should show 2 negative records. |
| A reply takes over a minute | An occasional model-provider delay; wait for it to complete. |

## 5. Evaluation and evidence

| Purpose | Command | Output | Time |
|---|---|---|---|
| Full evaluation: 37 scenarios × 3 runs | `python scripts/run_evaluation.py --runs 3 --label release` | Summary printed; results saved to `docs/evaluation/results-release.json` | About 9 min |
| Add DeepEval faithfulness and relevancy | add `--deepeval` to the command above | Scores included in the results | +3 min |
| Final confirmation run used for submission (2026-10-20) | `py scripts/run_evaluation.py --runs 1 --label aditi-final` | `docs/evaluation/results-aditi-final.json`: 37/37 passed | Not recorded |
| Show saved metrics | `python scripts/show_metrics.py` | Quality, consistency, category and DeepEval tables | Instant |
| One scenario's results | `python scripts/show_case_results.py <scenario id>` | Status in each saved run | Instant |
| List the scenarios | `python scripts/list_scenarios.py` | Coverage table and all 37 prompts | Instant |
| Prompt comparison (Phase 3) | `python scripts/compare_prompts.py` | Rewrites the tables in `docs/prompt_comparison_table.md` | About 3 min |
| With vs without retrieval (Phase 4) | `python scripts/compare_retrieval.py` | Rewrites the tables in `docs/retrieval_comparison.md` | About 1 min |
| Baseline vs copilot (Phase 2) | `python baseline_agent/run_baseline.py --with-copilot` | Rewrites `baseline_agent/baseline_limitations.md` and the interaction log | About 1 min |
| Failure drills (Phase 8) | `python scripts/run_failure_drills.py` | Six simulated failures, on temporary copies | About 30 s |
| Latency and errors | `python scripts/latency_report.py --since-minutes 30` | Per-stage latency, errors and blocked requests | Instant |

On Windows, use `\` in script paths (for example `python scripts\show_metrics.py`). Saving with a `--label` replaces the earlier file with that label. Evaluation runs file mock tickets only to a temporary location, never to the demo queue. The comparison scripts keep the hand-written analysis below the marker line in each report.

## 6. Scripts

All in `scripts/` unless stated.

| Script | Purpose |
|---|---|
| `build_faiss_index.py` | Extract the knowledge PDFs and build the department search indexes |
| `ingest_documents.py` | Extract and validate the knowledge PDFs (called by `build_faiss_index.py`) |
| `create_demo_knowledge_pdfs.py` | Regenerate the synthetic knowledge PDFs |
| `health_check.py` | Check every dependency before use |
| `run_evaluation.py` | Run the evaluation suite |
| `show_metrics.py`, `show_case_results.py`, `list_scenarios.py` | View saved evaluation results and scenarios |
| `compare_prompts.py` | Compare the four planner prompt variants |
| `compare_retrieval.py` | Compare answers with and without retrieval |
| `run_rlhf_pipeline.py` | The feedback loop: `status`, `propose`, `evaluate <id>`, `approve <id> --role policy_admin`, `reject <id> --role policy_admin`, `rollback --role policy_admin` |
| `run_failure_drills.py` | Simulate dependency failures |
| `latency_report.py` | Summarise latency and errors from the event log |
| `export_submission_log.py` | Export the sanitized run log for submission |
| `start_mcp_server.py` | Start one MCP server manually, for debugging; normally the app starts them per call |
| `baseline_agent/run_baseline.py` | Run the baseline and the copilot on the same messages |

## 7. Tests

```
python -m unittest discover -s tests
```

(The same command works in Windows PowerShell with the environment active.)

55 tests, about 30 seconds. They cover authentication, settings, retrieval scoping, tool authorization and MCP calls, multi-step plans and memory, feedback adaptation and policy approval, escalation, and the evaluation scoring rules. A few make model calls if a key is set; the rest run offline.

## 8. Project structure

| Folder | Contents |
|---|---|
| `app/` | Streamlit chat interface, sign-in, request context and application service |
| `orchestrator/` | The deterministic controller: routing, authorization, confirmation and reporting |
| `agent/` | Triage, planning, knowledge support and answer drafting; prompts; memory projection; escalation summaries |
| `knowledge/` | Approved knowledge books (`raw/`), extracted articles, access rules, search indexes |
| `tool_retrieval/` | Document loading, chunking, embeddings and FAISS search |
| `tools/` | Tool registry and schemas, the authorization gateway, the MCP gateway, and escalation tickets |
| `mcp/servers/` | The Salesforce, ERP and HRMS MCP servers |
| `policy_rlhf/` | Policy checks, feedback collection and reviewed policy updates |
| `safety/` | Credential detection, personal-data masking and output validation |
| `session/` | Multi-step plan state |
| `monitoring/` | Event building, logging, correlation IDs and the submission export |
| `evaluation/` | Evaluation harness, metrics and policy before/after comparison |
| `baseline_agent/` | The Phase 2 rule-based baseline, its app and comparison results |
| `config/` | Settings loaded from the environment |
| `data/` | Evaluation scenarios, the action policy and its history, and feedback |
| `docs/` | Submission documents and evidence |
| `scripts/` | Command-line tools (section 6) |
| `tests/` | Automated tests |

The project's requirements and design documents are in `../requirements/` and `../design/`. The synthetic employee directory and business data samples are in `../design/samples/`.

## 9. Data and state

| Data | Location | Notes |
|---|---|---|
| Synthetic business data | `../data/runtime-fixtures/` | Created from `../design/samples/` on first use and changed by transactions. Delete the folder to reset. |
| Action policy | `data/policy/policy.json` | Versioned. Missing, malformed or unapproved policy disables all transactions. |
| Policy history and review queue | `data/policy/history/`, `data/policy/review_queue.jsonl` | Earlier policy versions for rollback, and feedback-derived proposals |
| Employee feedback | `data/feedback/feedback_store.jsonl` | Ratings and reason codes only; not in git and **not included in this submission package**. The approved outcome is recorded in `data/policy/` |
| Event log | `logs/copilot-runtime.jsonl` | Event metadata and timings only; rotates at 2 MB; not in git. The submitted export `../submission/logs/capstone-run.jsonl` (450 events, 2026-10-20) is currently identical to it |
| Mock escalation tickets | `logs/demo-escalations.jsonl` | Demo queue with privacy-minimized summaries; not in git, but included in the submission as evidence |
| Evaluation results | `docs/evaluation/` | Saved runs cited by the evaluation report |
| Submission log | `../submission/logs/capstone-run.jsonl` | Exported, sanitized events from a real run |

Conversation memory exists only in the running Streamlit session and is never written to disk.

## 10. Security notes

- **API key:** read only from `.env` or the environment, never stored in code, and never printed by the health check or logs. Remove your key from `.env` before sharing the project.
- **Demo sign-in only:** the employee ID as password is for demonstration. With `APP_ENV=production` and demo sign-in enabled, the app refuses to start.
- **Synthetic data only:** do not add real employee, customer or financial data.
- **No sensitive data in logs:** logs, feedback and tickets hold metadata, reason codes and topic words only. Messages containing credentials are blocked and never stored.
- **Mock integrations:** transactions and escalations change only local demo data.

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: streamlit` | Activate the virtual environment (`source ../.venv/bin/activate`), or run `../.venv/bin/python -m streamlit run app/streamlit_app.py` |
| Windows: `streamlit` is not recognized | Activate with `..\.venv\Scripts\Activate.ps1`, or run `..\.venv\Scripts\python -m streamlit run app\streamlit_app.py` |
| Windows: "running scripts is disabled on this system" | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again |
| Health check says "API key missing" and skips the model checks | Set `OPENAI_API_KEY` in `.env` (section 2, step 3) |
| Health check: language model fails with an authentication error | The key is wrong, expired, or needs `OPENAI_BASE_URL` (Vocareum keys) |
| Answers begin "The assistant's language model is unavailable…" | The model call failed; check the key and network. The copilot falls back to labelled knowledge passages and rule-based planning. |
| Health check: missing index | Run `python scripts/build_faiss_index.py` |
| "The approved action policy is unavailable" | `data/policy/policy.json` is invalid or has `"approved": false`; fix it, restore it with `git checkout -- data/policy/policy.json` if you use Git, or restore the previous version with `python scripts/run_rlhf_pipeline.py rollback --role policy_admin` |
| A transaction reports an unexpected state | Reset the demo data: `rm -rf ../data/runtime-fixtures` (Windows: `Remove-Item -Recurse -Force ..\data\runtime-fixtures`) |
| Runs without any key | Offline mode: keyword rules replace triage and planning, keyword search replaces embeddings, and answers show passages instead of drafted text. Rebuild the indexes without a key to use the offline embeddings. |

## 12. Documentation

| Document | Contents |
|---|---|
| `docs/problem_framing.md` | Persona, workflow, problem, scope, inputs and outputs, constraints, success criteria |
| `docs/demo_script.md` | Part A: five forced demo interactions |
| `docs/phase_evidence.md` | Part B: evidence for each capstone phase |
| `docs/prompt_comparison_table.md` | Prompt variants compared on the same test set |
| `docs/evaluation_report.md` | Scenarios, metrics, results, root cause analysis and next steps |
| `docs/evaluation/` | Saved evaluation results (before, after, release, final confirmation) and DeepEval scores |
| `docs/engineering_justification.md` | Design decisions, trade-offs, safety approach, deployment assumptions |
| `docs/retrieval_comparison.md`, `docs/retrieval_comparison.jsonl` | Answers with and without retrieval |
| `docs/planning_memory.md` | Multi-step planning and memory rules |
| `docs/feedback_adaptation.md` | Feedback loop and policy adaptation |
| `../submission/screenshots/`, `../submission/logs/` | Screenshots (index in `docs/phase_evidence.md`) and the exported run log |
| `docs/engineering_justification.md` | Design decisions, trade-offs, framework use, safety approach and deployment |
| `docs/retrieval_comparison.md` | Answers with and without retrieval |
| `docs/planning_memory.md` | Multi-step planning and memory |
| `docs/feedback_adaptation.md` | The feedback and policy adaptation loop |
| `baseline_agent/baseline_limitations.md` | The baseline agent's limitations |
