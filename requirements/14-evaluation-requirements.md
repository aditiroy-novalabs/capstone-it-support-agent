# 14. Evaluation Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| EVA-01 | Maintain a versioned evaluation set spanning intents, users/roles, per-session authentication outcomes, department-scoped How-To documents, tool outcomes, ambiguity, safety, privacy, and failure conditions. | Must | Test cases record expected behavior, department/role, expected visible source IDs, risk label, source/tool fixtures, and version; tests include valid login, unknown/inactive employee, mismatched demo password, logout/expiry/re-login, credential non-propagation, cross-department denial, and CXO visibility; test data is synthetic and contains no real credentials/PII. |
| EVA-02 | Compare baseline, LLM prompt variants (2–3), retrieval, and tool-enabled behavior on the same relevant test cases. | Must | The prompt comparison table uses an unchanged test set and includes Prompt -> Output -> What Improved/Worsened, following the course rule. |
| EVA-03 | Evaluate task accuracy, answer correctness, faithfulness, answer relevancy, toxicity, hallucination, retrieval quality, tool/escalation correctness, PII leakage, latency, and reliability as separate dimensions using DeepEval and deterministic checks. | Must | DeepEval scores faithfulness, answer relevancy, toxicity, hallucination, and reference-based correctness; deterministic labeled checks score intent/action accuracy, tool gates, retrieval, and PII masking. Each metric has a definition, expected inputs, numerator/denominator or aggregation, version, and predeclared threshold; critical failures cannot be hidden by an aggregate. |
| EVA-04 | Analyze at least one failure to root cause, implement a targeted fix, and show before/after evidence without changing the test case. | Must | The report includes failing input/output, root cause, change, repeated test result, and any residual risk. |
| EVA-05 | Run regression and adversarial tests for every release-relevant prompt, retrieval, tool, memory, safety, and feedback change. | Must | A recorded test run identifies code/config/index/prompt versions and blocks release on any critical safety regression. |

## Recommended evidence package

- Phase 2 baseline examples and at least two baseline limitations.
- Prompt comparison table across 2–3 strategies on identical cases.
- Retrieval tests with/without RAG and missing/conflicting evidence behavior.
- Correct and incorrect tool selection, a failed tool call, and safeguards against loops/misuse.
- Multi-turn memory/planning test, feedback before/after test, and one failure fix.
- Safety demonstration, sanitized logs, latency/error capture, and deployment assumptions.

These align to the capstone's minimum evidence checklist; narrative claims without test artifacts are insufficient.