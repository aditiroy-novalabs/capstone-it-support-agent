# 1. Project Overview

## Purpose

Define the **Enterprise IT Support Copilot**, an auditable, safety-first employee copilot for approved guidance and role-gated workflows across Salesforce, ERP, and HRMS, with shared identity and IT-support guidance. This artefact frames the capstone implementation of Customer Support Scenario 3; it is not authorization to connect to production systems.
The approved local knowledge set comprises Finance, HR, and Sales domain books plus IT support guidance available to all authenticated employees. IT guidance does not grant authority to reset credentials, provision access, or execute ITSM actions; business transactions remain role-gated and fixture-backed.

## Vision

An employee can ask for help or a supported business transaction in natural language and receive grounded guidance, a permitted system action, or a clear handoff. Finance users can transact only in ERP, HR users only in HRMS, Sales users only in Salesforce, and CXO users may access any of those transaction families while remaining subject to the same checks. The copilot must make uncertainty visible and never substitute generated text for an authoritative policy or system-of-record result.

## Goals

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| OVR-01 | Provide a conversational entry point for department-specific How-To guidance from the approved document repository and role-authorized Salesforce, ERP, and HRMS workflows, plus shared identity support. | Must | A demo user can submit an in-scope question and receive a grounded, cited answer from documents visible to their trusted department, a safely gated action permitted for their department, or an escalation; cross-domain retrieval and transaction attempts are denied. |
| OVR-02 | Demonstrate the capstone evolution from baseline agent through LLM, retrieval, tools, planning/memory, feedback, deployment readiness, and evaluation. | Must | Repository artefacts and demo evidence identify the capability and phase used in each demonstrated workflow. |
| OVR-03 | Improve employee self-service while preserving human ownership of approvals, privileged operations, and unresolved cases. | Must | No demonstrated workflow bypasses an approval or grants privilege solely on agent recommendation. |
| OVR-04 | Measure usefulness, groundedness, safety, escalation quality, and operational behavior against a documented baseline. | Must | An evaluation report contains metric definitions, baseline and final results, test-set details, and at least one analyzed failure with a fix. |

## Target users

Finance, HR, Sales, and CXO employees are the primary users of the business-application workflows; employees also use shared password-reset guidance and other approved support. Application administrators, human support responders, and security responders are supporting stakeholders for configuration, escalation, and review, not default transaction roles. See [User Personas](03-user-personas.md).

## Implementation notes

For the capstone prototype, use the specified Python, Streamlit, LangChain, FAISS, DeepEval, and separate FastMCP server stack with synthetic employee, Salesforce, ERP, and HRMS JSON fixtures. The production target must separately validate enterprise SSO, trusted department/role claims, approved model hosting, system APIs, identity assurance, data residency, and retention. Provider credentials must be supplied through a secret manager or local environment variable, never committed or shown in evidence.