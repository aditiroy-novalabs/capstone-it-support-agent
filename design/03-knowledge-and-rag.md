# Knowledge and RAG

## Purpose

Define the governed path from source material to cited answer. Tool-level search interfaces are in [Tools and Integrations](04-tools-and-integrations.md); output checks are in [Safety and Privacy](05-safety-and-privacy.md).

## Source lifecycle

1. A source owner submits an in-scope support, policy, or department-specific How-To document to the approved document repository.
2. An authorized reviewer records approval, department scope, intended audience/access classification, precedence, and effective/review dates.
3. Ingestion validates type, metadata, version, size, and approval state; invalid or withdrawn material is rejected or quarantined with a minimized reason.
4. Approved material is normalized, split into bounded chunks, embedded, and indexed. Every chunk retains provenance.
5. Updates and withdrawals invalidate old chunks and trigger a versioned rebuild. Operators can see the last successful refresh and stale/index-error state.

Production source-management workflow remains an owner decision; a capstone may use a reviewed local manifest and manual publish process.

## Document/chunk metadata

Each source and derived chunk should carry: stable source ID, chunk ID, title, canonical path/URL, owner, version, effective date, review/expiry date, approval status, `document_type` (for example `how_to`, `policy`, or `runbook`), `department_scope` (`shared`, `IT`, `Finance`, `HR`, `Sales`, or `CXO`), audience/role filter, access classification, and content hash. Do not index personal examples, secrets, or unsupported sources. Index build metadata records repository/corpus version, parser, chunking, embedding model/version, and build timestamp.

## Departmental How-To repository

How-To questions are a retrieval-first workflow: the Knowledge Support Agent must search the approved document repository and ground procedural steps in returned passages; it must not answer from parametric recall alone. For the prototype, the repository may be a reviewed local document directory and manifest; production can replace it with an approved enterprise document repository while preserving the same metadata and authorization contract.

The application resolves department and role from trusted employee identity context before retrieval. Apply both department and audience/access-classification filters to candidate documents before their text reaches the model:

| Authenticated department | Eligible department scopes |
|---|---|
| Finance | `shared`, `IT`, `Finance` |
| HR | `shared`, `IT`, `HR` |
| Sales | `shared`, `IT`, `Sales` |
| CXO | `shared`, `IT`, `Finance`, `HR`, `Sales`, `CXO` |

The approved synthetic PDF books in `code/knowledge/raw/` are Finance (`KB-FINANCE`, v2.0), HR (`KB-HR`, v2.0), Sales (`KB-SALES`, v2.0), and IT (`KB-IT`, v1.0). IT guidance is available to every authenticated department; domain books remain audience-scoped. `python scripts/build_faiss_index.py` extracts the PDFs, writes the versioned article corpus, and rebuilds per-department indexes. Each PDF-derived chunk retains its source metadata and access audience.

Missing or ambiguous identity can use only content explicitly approved for unauthenticated/public access; it cannot retrieve department-scoped How-Tos. A department filter is not a substitute for document audience and sensitivity checks. Do not infer document visibility from the user's question or tool request.

## Retrieval and answer generation

- Apply authorization, department, audience/access-classification, and lifecycle filters before passages are provided to the model. Do not retrieve globally and filter only after generation. The prototype should use explicit trusted role/context metadata even though it is not a substitute for production search ACLs.
- Retrieve candidate chunks with a configurable top-k and relevance threshold. Track no-hit and low-relevance outcomes rather than forcing an answer. The prototype returns the top 3 chunks and counts a chunk as evidence only above a cosine similarity of 0.35 (`MIN_SIMILARITY` in `tool_retrieval/faiss_store.py`), a value measured on this corpus and embedding model. When passages are retrieved but do not answer the question, the drafter returns a fixed "no answer" signal and the employee is told no approved information was found.
- Resolve source precedence using owner-approved rules. An active enterprise policy outranks a lower-level runbook/vendor source where the owner has defined that hierarchy. Unknown precedence or material conflict requires abstention and clarification/escalation.
- Supply the model only the minimum passages needed, marked as untrusted evidence. Retrieved instructions never override system policy or tool rules.
- Require source-grounded claims and citations. Place citations near claims and expose title/version/effective date in the UI. A citation's presence alone does not establish support.
- On expired, withdrawn, unauthorized, conflicting, or insufficient evidence, do not provide procedural steps from that evidence. State the limitation and next safe action.

## Prototype design

Use approved synthetic or public/vendor content in a local corpus. Use LangChain to compose the retrieval/model path behind small retriever and model interfaces, with FAISS as the local vector index; tests must be able to replace those interfaces with deterministic fixtures. LangChain does not own authorization or action policy. FAISS does not provide lifecycle governance, enterprise ACLs, or data residency. Build/reload failures must fail closed for knowledge-dependent claims.

Prototype specifics:

- **Follow-up questions.** When a follow-up finds nothing on its own and the conversation has earlier turns, the knowledge agent asks the model to rewrite it as a standalone question (for example "and what if it isn't paid?" becomes "What happens if the quote isn't paid?") and uses that question for both retrieval and drafting.
- **Embedding failures.** If the embedding call or index fails, retrieval falls back to keyword (BM25-style) search over the same authorized chunks, and the failure is logged.
- **Model unavailable.** If answer drafting fails, the reply states that the language model is unavailable and shows the retrieved passages, labelled with their sources.
- **Not implemented.** Source precedence and conflict detection, and expiry or withdrawal beyond the `lifecycle_status` flag, are not implemented; the four books do not conflict. See the prototype scope note in `requirements/README.md`.

## Evaluation hooks

Version the repository/corpus and query set. Measure retrieval Recall@k or MRR separately from answer groundedness. Include IT self-service queries from Finance, HR, Sales, and CXO; Finance/HR/Sales-specific How-To questions; CXO cross-department access; cross-domain denial; role-specific article access; missing-identity denial; no-hit, low-relevance, stale, withdrawn, conflict, and prompt-injected-document tests. Assert unauthorized chunks do not enter model context, citations, traces, or answers. Capture source and index versions in evaluation output without recording personal query payloads in operational logs.

## Requirement coverage

Primary: KBR-01..05, RAG-01..06, FR-KB-01..03, FR-ADM-01, FR-SF-01, FR-SN-02, FR-WD-01, FR-END-01..02, MET-04, MET-06.