# Runtime Logs

| File | Contents |
|---|---|
| `copilot-runtime.jsonl` | The working event log: one JSON event per line with event type, component, stage, outcome, reason code, duration, timestamp and opaque IDs. No messages, answers, retrieved text, tool payloads, credentials or personal data. Rotates at 2 MB. |
| `demo-escalations.jsonl` | The mock escalation queue: one ticket per line with queue, reference, record IDs (owner IDs masked) and a privacy-minimized summary. |

Both files are kept out of source control but are included in the submission package as supporting evidence. They have been checked to contain metadata only. The runtime log covers the whole development period, including evaluation runs, failure drills and tests, so it is noisier than a single demonstration.

The curated record of a single demonstration run is `../../submission/logs/capstone-run.jsonl`, produced with `python scripts/export_submission_log.py`. The event contract is in `../../design/11-observability-logging.md`.
