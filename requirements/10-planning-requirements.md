# 10. Planning Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| PLN-01 | Decompose multi-step requests into a bounded sequence of allowed steps, identifying required evidence, authorization, confirmation, and completion checks before tool use. | Must | A multi-step demo shows a concise plan/state trace; every invoked action passes deterministic policy checks and has a stopping condition. |
| PLN-02 | Re-plan or stop when evidence is missing, sources conflict, a prerequisite fails, a user changes intent, or a sensitive signal appears. | Must | Injected failure cases halt dependent actions, state what failed, and escalate when appropriate; no later step executes after a safety stop. |
| PLN-03 | Prevent loops and excessive calls with maximum step/tool-call budgets, retry rules, and a clear handoff threshold. | Must | Tests force repeated tool errors and verify bounded calls, no duplicate side effects, and a truthful final status. |

## Implementation note

Expose the plan as user-facing milestones and status, not hidden chain-of-thought. Persist only what is necessary to execute and explain the workflow; do not retain sensitive intermediate reasoning.