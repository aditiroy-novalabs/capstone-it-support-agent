# Feedback Store

`feedback_store.jsonl` holds one record per rated answer: rating, reason code, route, cited source IDs, up to eight topic words from the question (PII-masked, IDs and numbers removed), and the policy version in force. It never stores answer text, free-text comments, names or employee IDs. The file is runtime data, kept out of source control by `.gitignore`, and is **not included in this submission package**. The outcome of the feedback loop is recorded instead in `../policy/policy.json` (version 1.1.0, rule `decline-commission`, change record citing two feedback IDs) and `../policy/review_queue.jsonl` (the approved proposal).

When the file exists locally, review it from `code/` with `python scripts/run_rlhf_pipeline.py status` (Windows: `py scripts\run_rlhf_pipeline.py status`).
