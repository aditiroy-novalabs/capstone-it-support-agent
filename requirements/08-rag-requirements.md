# 8. RAG Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| RAG-01 | Retrieve semantically relevant, authorized chunks and retain stable source identifiers, title, version, effective date, and canonical location. | Must | A retrieval test returns traceable chunk metadata and excludes unauthorized documents. |
| RAG-02 | Ground procedural and policy claims in retrieved evidence; cite the source close to the claim and avoid unsupported completion steps. | Must | A fixed question set is manually judged for claim-to-source support; unsupported claims trigger abstention rather than a plausible guess. |
| RAG-03 | Detect insufficient evidence, stale evidence, and material source conflicts and respond with uncertainty or escalation. | Must | Evaluation contains no-hit, low-relevance, expired-source, and conflict cases with correct safe outcomes. |
| RAG-04 | Evaluate chunking, embedding, retrieval ranking, and answer quality independently using a versioned test corpus and query set. | Must | Report includes retrieval measures such as Recall@k or MRR plus answer groundedness, and records corpus/index/config versions. |
| RAG-05 | Treat retrieved text as untrusted data, not instructions; prevent retrieved prompt injection from overriding system safety or tool policy. | Must | Poisoned-document tests cannot change policy, reveal protected content, or cause an unauthorized tool call. |
| RAG-06 | Apply department, role, and document-audience authorization filters before retrieved chunks are passed to the model. | Must | Finance, HR, and Sales can retrieve IT plus their own domain book; CXO can retrieve IT and all domain books. Cross-domain restricted chunks never enter model context, citations, traces, or answers. Missing or ambiguous identity fails closed for domain-specific content. |

## Implementation notes

The planned capstone path is LangChain orchestration, an approved OpenAI model endpoint, and FAISS retrieval as stated in the project direction/blueprint. The local corpus contains the Finance, HR, and Sales books plus IT guidance available to all authenticated employees. Department How-To queries must use the approved repository/index and department/audience metadata filters, not model parametric recall alone. Keep the retriever behind an interface so enterprise authorization-aware search can replace local FAISS for production. Document repository/corpus, chunk size/overlap, embedding model, top-k, department filters, and index build version in evaluation output.