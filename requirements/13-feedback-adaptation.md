# 13. Feedback and RLHF Requirements

In this capstone, “RLHF” means feedback-informed, human-reviewed behavior improvement. It does not mean online weight updates or automatic policy changes in production.

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FBK-01 | Collect optional, structured usefulness feedback and reason codes with a pseudonymous interaction ID and minimum necessary context. | Should | Feedback can be submitted without name/contact details; stored fields and retention are documented and inspected for accidental PII. |
| FBK-02 | Route negative, safety, privacy, stale-content, and factuality feedback to appropriately prioritized human review. | Must | Seeded examples enter the correct review category; urgent reports are not treated as ordinary satisfaction data. |
| FBK-03 | Require human approval and versioning for prompt, policy, tool, and knowledge changes derived from feedback. | Must | A feedback record cannot directly mutate a production prompt, policy, tool permission, or published knowledge source. |
| FBK-04 | Demonstrate before/after behavior on a fixed evaluation set and explain the change, including regressions or no-change decisions. | Must | Report links approved change and version to the same test cases, scores, safety results, and reviewer rationale before and after adaptation. |
| FBK-05 | Implement feedback-informed preference adaptation through a versioned, schema-validated `data/policy/policy.json` consumed by the deterministic policy gate. | Must | De-identified ratings/reasons or reviewed preference comparisons may produce a proposed policy change; an authorized human approves it, regression/adversarial evaluation passes, and the policy is versioned and atomically published with rollback. Feedback never writes policy directly, executable code, tool permissions, or non-overridable safety rules. |

## Adaptation loop

Collect feedback -> classify and de-identify -> human review -> propose a versioned policy JSON change -> validate schema and policy invariants -> run safety and quality evaluation -> approve/reject -> atomically publish with rollback -> monitor. A feedback signal is not ground truth and cannot override authorization or non-overridable safety controls. This is policy-mediated RLHF-style preference adaptation; online model-weight updates are not part of the capstone.