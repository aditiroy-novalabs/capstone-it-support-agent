# 6. Non-Functional Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| NFR-01 | Protect confidentiality and integrity of prompts, retrieved documents, tool calls, feedback, and administrative configuration in transit and at rest according to enterprise classification. | Must | Architecture review identifies each data flow and control; demo secrets are synthetic; production transport/storage encryption and key management are verified before release. |
| NFR-02 | Enforce authentication, authorization, least privilege, and separation of duties for employee, agent, administrator, and security workflows. | Must | Access-control tests show unauthorized users cannot read another employee's case, change configuration, or invoke elevated operations. Transaction tests prove Finance->ERP, HR->HRMS, Sales->Salesforce, CXO->all three, and denial of every cross-domain/missing-role call at both application and MCP-server boundaries. |
| NFR-03 | Meet an agreed response-time service objective for answer and tool workflows, measured separately by path. | Should | Evaluation reports p50/p95 latency for retrieval-only, LLM-only, and tool paths; production thresholds are set with the service owner before launch. |
| NFR-04 | Degrade gracefully when the model, retrieval index, policy source, or an integration is unavailable. | Must | Fault-injection tests return a clear limitation, preserve a safe retry/handoff option, and never invent a successful result. |
| NFR-05 | Make answers and actions explainable through source citations, tool outcome references, and human-readable uncertainty/escalation reasons, without exposing hidden reasoning or secrets. | Must | A reviewer can trace each factual procedure to a source and each claimed action to an API result or explicit mock. |
| NFR-06 | Support reproducible builds, configuration, evaluation runs, prompt versions, and deployment rollback. | Must | A clean-environment run follows documented steps; artifact versions and test outcomes can be reproduced without committing credentials or personal data. |

## Measurement note

The capstone must establish achievable thresholds from a measured baseline or clearly label them as provisional. Do not claim production availability, latency, or scale based only on a local Streamlit demonstration.