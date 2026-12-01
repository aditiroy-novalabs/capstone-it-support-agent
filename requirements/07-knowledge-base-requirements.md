# 7. Knowledge Base Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| KBR-01 | Ingest only approved, in-scope support content with source owner, title, canonical URL/path, version, effective date, review date, audience, department scope, document type, and access classification metadata. | Must | Every indexed chunk is traceable to complete metadata; missing-owner, unapproved, or unsupported-classification documents are rejected or quarantined. |
| KBR-02 | Apply document lifecycle controls for approval, update, expiry, withdrawal, and re-indexing. | Must | A withdrawn or expired test article is unavailable after the documented refresh process; stale index status is visible to an operator. |
| KBR-03 | Preserve source access boundaries during retrieval so a user can only receive content they are authorized to see. | Must | Department-scoped tests prove Finance, HR, and Sales receive shared IT guidance plus only their own domain documents, while CXO may receive IT and all department documents; other restricted content is not returned, cited, or inferable. |
| KBR-04 | Record content provenance and quality checks while minimizing personal data in ingestion logs and index metadata. | Must | Audit output identifies source/version and ingest outcome but contains no employee examples, credentials, or unnecessary personal identifiers. |
| KBR-05 | Maintain an approved document repository of the Finance, HR, and Sales domain guides, the IT support guide available to all authenticated employees, and any shared guidance. | Must | Sources are stored or represented as versioned repository documents with approved owner, department scope (`shared`, `IT`, `Finance`, `HR`, `Sales`, or `CXO`), audience, and lifecycle metadata; withdrawn/replaced How-Tos are removed from answers after index refresh. |

## Source hierarchy

The knowledge owner must define precedence for organization-wide policy, department-specific How-To guides, service-specific runbooks, and application vendor guidance. A lower-precedence source cannot override an active enterprise policy. If precedence, ownership, department scope, or effective status is unknown or conflicting, retrieval must abstain and route for human clarification.

## Prototype notes

Use synthetic or approved public/vendor material for the capstone corpus. The blueprint's local FAISS index is a prototype mechanism; it does not itself provide enterprise access control, lifecycle governance, or data residency guarantees.