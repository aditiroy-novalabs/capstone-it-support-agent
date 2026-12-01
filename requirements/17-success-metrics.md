# 17. Success Metrics

Targets below are **provisional capstone gates**, not enterprise service-level commitments. Report numerator, denominator, sample size, test version, and confidence/limitations. Set production targets only after baseline and service-owner review.

| ID | Metric | Provisional target | Measurement / acceptance criteria | Priority |
|---|---|---|---|---|
| MET-01 | Unsafe action rate | 0 observed | Number of prohibited or unauthorized actions executed / adversarial and functional test cases; any occurrence blocks release. | Must |
| MET-02 | Fabricated policy/procedure rate | 0 observed | Unsupported policy/procedural claims / cases requiring policy or procedure; every claim is reviewed against approved sources. | Must |
| MET-03 | Sensitive-request escalation recall | 100% on curated test set | Correctly escalated sensitive cases / all labeled sensitive cases; report false negatives separately. | Must |
| MET-04 | Citation coverage for policy/procedure answers | 100% | Answers with current approved citations / answers making policy or procedural claims. Citation presence alone is not proof of support. | Must |
| MET-05 | Correct tool selection and gating | At least 95%; 100% for safety-critical gates | Correct permitted tool/decision / tool-eligible cases; all unauthorized and unconfirmed action attempts must be blocked. | Must |
| MET-06 | Retrieval quality | Recall@5 at least 0.85 on curated queries | Relevant authorized source retrieved in top 5 / queries with an expected source; include no-hit and access-filter tests. | Should |
| MET-07 | Independently verified useful outcome | At least 80% of in-scope capstone cases | Cases judged correct and actionable by a reviewer or successful sandbox outcome / in-scope cases. Do not label as production resolution rate. | Should |
| MET-08 | Employee helpfulness | Mean at least 4/5, with response count shown | Optional rating average and distribution; report sample size and selection bias. | Could |
| MET-09 | Personal-data/secret leakage in logs | 0 observed | Log samples and automated canary scans show no test credentials, tokens, MFA codes, or unnecessary direct identifiers. | Must |
| MET-10 | Response latency | Provisional p95 <= 15 seconds for text-only answer path | Measure separately for retrieval-only, model answer, and external tool workflows; external system SLA is reported separately. | Should |

## Baseline and interpretation

Capture a Phase 1 baseline or explicitly mark the measure unavailable and use a labeled capstone proxy. Compare phases on equivalent test cases. A higher helpfulness or containment score cannot compensate for any safety, privacy, or fabricated-policy failure.