# MULTI-AGENT PROJECT BLUEPRINT
> **How to use:** Fill Sections 1–4 with your project requirements.
> Hand this file to an LLM (Claude, GPT-4, etc.) with the prompt at the bottom.
> All code in every file of the folder structure below will be generated automatically.
>
> **Stack for this blueprint:** No external database is used anywhere in this project. All
> knowledge/context retrieval is done with an in-memory **FAISS** vector index (built from
> `knowledge/raw/` at startup, optionally cached to disk as index files for faster reloads).
> The user interface is a single **Streamlit** app — there is no separate backend API layer.

---

## SECTION 1 — PROJECT REQUIREMENTS
> Fill this section. Everything else is generated from it.

```yaml
project_name: "Enterprise IT Support Copilot"
business_problem: "Provide grounded employee support and safely gated Salesforce, ERP, and HRMS workflows with department-scoped authorization."
domain: "Enterprise applications and employee operations"
primary_users: "Finance, HR, Sales, and CXO employees; service desk, application administration, and security responders as supporting stakeholders"
success_metrics:
  - "0 cross-domain or unauthorized transaction executions"
  - "100% of consequential actions pass their required identity, business-rule, and confirmation checks"
  - "0 unmasked PII values in user-visible output or operational logs"
constraints:
  - "Finance may transact only in ERP; HR only in HRMS; Sales only in Salesforce; CXO may access all three without bypassing transaction checks"
  - "Use separate allowlisted FastMCP servers with isolated synthetic JSON fixtures for Salesforce, ERP, and HRMS; no live enterprise APIs"
  - "Resolve department and role from trusted employee identity context, never from chat text"
  - "Mask all PII before any user-visible content is rendered"
```

---

## SECTION 2 — AGENTS
> One block per agent. Copy the block to add more.

```yaml
agents:

  - name: ""               # snake_case, e.g. "router_agent"
    role: ""               # one line, e.g. "Classifies incoming requests"
    input:                 # what this agent receives
      - field: ""
        type: ""           # string | int | list | object | bool
        description: ""
    output:                # what this agent returns
      - field: ""
        type: ""
        description: ""
    system_prompt: |
      # Write the agent's instruction here.
      # Be specific about tone, format, constraints.
    tools_used:            # list tool names from Section 3
      - ""
    on_failure: ""         # "escalate" | "retry" | "default_response"

  - name: ""
    role: ""
    input:
      - field: ""
        type: ""
        description: ""
    output:
      - field: ""
        type: ""
        description: ""
    system_prompt: |
      #
    tools_used:
      - ""
    on_failure: ""
```

---

## SECTION 3 — TOOLS
> One block per tool. Copy the block to add more.

```yaml
tools:

  - name: ""               # snake_case, e.g. "search_knowledge_base"
    description: ""        # what it does in one line
    used_by:               # agent names from Section 2
      - ""
    parameters:
      - name: ""
        type: ""
        required: true
        description: ""
    returns: ""            # describe return value
    integration: ""        # "rest_api" | "faiss" | "file" | "crm" | "custom"
    rate_limit: ""         # e.g. "100/hour" or "none"

  - name: ""
    description: ""
    used_by:
      - ""
    parameters:
      - name: ""
        type: ""
        required: true
        description: ""
    returns: ""
    integration: ""
    rate_limit: ""
```

---

## SECTION 4 — CONFIGURATION
> Fill what you know. Defaults are pre-set.

```yaml
llm:
  model: "claude-3-5-sonnet-20241022"   # or "gpt-4o", "gemini-pro"
  temperature: 0.7
  max_tokens: 2000

knowledge_base:
  enabled: false           # true if you have documents to search
  source_folder: "./knowledge/raw/"
  file_types:              # pdf | txt | json | csv | md
    - ""
  chunk_size: 512
  overlap: 50
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  vector_store: "faiss"    # always "faiss" — in-memory index, no external vector DB

safety:
  block_pii: true
  block_prompt_injection: true
  check_output_toxicity: true
  custom_blocked_topics:
    - ""

evaluation:
  framework: "deepeval"    # "deepeval" | "ragas" | "custom"
  metrics:
    - "accuracy"
    - "correctness"
    - "faithfulness"
    - "answer_relevancy"
    - "toxicity"
    - "hallucination"
    - "retrieval_recall_at_k"
    - "tool_authorization_accuracy"
    - "pii_leakage"
  test_cases:
    - input: ""
      expected: ""

monitoring:
  provider: "langfuse"     # "langfuse" | "datadog" | "none"
  log_level: "INFO"

ui:
  framework: "streamlit"
  port: 8501
  auth: "demo_fixture"     # prompt every new session; masked employee_id/password fields
  demo_password_rule: "password_equals_employee_id"  # synthetic local demo only; never production
  credential_handling: "validate_locally_then_discard; never send to agents/tools/logs"

authorization:
  default: "deny"
  employee_directory_fixture: "design/samples/employees.sample.json"
  department_tool_scopes:
    Finance: ["erp"]
    HR: ["hrms"]
    Sales: ["salesforce"]
    CXO: ["salesforce", "erp", "hrms"]

mcp:
  implementation: "FastMCP"
  transport: "stdio"
  servers: ["salesforce", "erp", "hrms"]
  fixture_mode: "isolated_synthetic_json_only"

deployment:
  platform: "docker"       # "docker" | "kubernetes" | "serverless"
  replicas: 1
  memory: "2Gi"
  cpu: "500m"
```

---

## SECTION 5 — FOLDER STRUCTURE & FILE CONTRACTS
> Do not edit this section. The LLM uses it to generate all code.

```
{project_name}/
│
├── README.md
├── requirements.txt
├── .env.example
├── config.py
│
├── docs/
│   ├── problem_framing.md          # What problem, why this approach
│   ├── agent_design.md             # Agent responsibilities and flow diagram
│   ├── prompt_comparison.md        # Prompt versions and reasoning
│   ├── evaluation_report.md        # Eval results and metrics
│   └── engineering_decisions.md    # Tech choices and trade-offs
│
├── knowledge/
│   ├── raw/                        # Drop source documents here (PDF, TXT, etc.)
│   ├── processed/
│   │   └── chunks.json             # Output of chunker.py
│   └── faiss_index/
│       ├── index.faiss
│       └── index.pkl
│
├── skills/
│   ├── SKILL_1.md                  # Domain knowledge card 1 (few-shot examples)
│   └── SKILL_2.md                  # Domain knowledge card 2
│
├── data/
│   ├── policy/
│   │   └── policy.json             # Business rules the agents must follow
│   ├── feedback/
│   │   └── feedback_store.json     # RLHF-style feedback collected at runtime
│   └── evaluation/
│       └── eval_rubric.json        # Test cases + scoring rubric
│
├── mcp/
│   ├── __init__.py
│   ├── server.py                   # MCP server exposing tools over protocol
│   └── client.py                   # MCP client used by agents to call tools
│
├── agent/
│   ├── __init__.py
│   ├── core_agent.py               # Orchestrator: routes input → correct agent(s)
│   ├── prompts.py                  # All system prompts in one place
│   ├── memory.py                   # Short-term (session) + long-term memory
│   ├── planner.py                  # Optional: multi-step plan before acting
│   └── agents/
│       ├── __init__.py
│       └── {agent_name}.py         # One file per agent defined in Section 2
│
├── tool_retrieval/
│   ├── __init__.py
│   ├── document_loader.py          # Load raw files from knowledge/raw/
│   ├── chunker.py                  # Split docs into chunks
│   ├── embedder.py                 # Embed chunks + build FAISS index
│   ├── faiss_store.py              # FAISS read/write helpers
│   └── retriever.py                # Query index, return top-k chunks
│
├── tools/
│   ├── __init__.py
│   ├── tool_registry.py            # Central dict: name → callable + metadata
│   ├── tool_search.py              # Semantic search over tool descriptions
│   ├── tool_escalate.py            # Escalation tool: notify human / create ticket
│   └── implementations/
│       ├── __init__.py
│       └── {tool_name}.py          # One file per tool defined in Section 3
│
├── policy_rlhf/
│   ├── __init__.py
│   ├── policy_checker.py           # Validate agent action against policy.json
│   ├── feedback_collector.py       # Collect thumbs-up/down + free text
│   └── policy_updater.py           # Summarise feedback → suggest prompt edits
│
├── safety/
│   ├── __init__.py
│   └── guardrails.py               # PII filter, prompt injection, toxicity check
│
├── monitoring/
│   ├── __init__.py
│   └── langfuse_logger.py          # Trace every agent call, tool call, latency
│
├── evaluation/
│   ├── __init__.py
│   ├── deepeval_harness.py         # Run test cases from eval_rubric.json
│   └── deepeval_metrics.py         # Custom metric definitions
│
├── ui/
│   ├── __init__.py
│   ├── app.py                      # Streamlit entrypoint: page config, session_state, startup
│   ├── components.py               # Reusable UI pieces (chat bubbles, sidebar, feedback widget)
│   └── state.py                    # Session-state helpers (history, trace_id, escalation flag)
│
├── logs/
│   ├── interactions.log
│   ├── mcp_events.log
│   ├── policy_changes.log
│   ├── eval.log
│   └── errors.log
│
└── deployment/
    ├── __init__.py
    ├── Dockerfile
    ├── docker-compose.yml
    ├── app.yml                     # Kubernetes manifest (optional)
    └── config.py                   # Env-specific overrides (dev/staging/prod)
```

---

## SECTION 6 — FILE CONTRACTS
> Each file's exact responsibility. Used by LLM to generate consistent code.

### `config.py`
- Load all env vars from `.env`
- Expose typed `Config` dataclass used across every module
- Fields: `model`, `temperature`, `max_tokens`, `log_level`, `enable_langfuse`, `enable_pii_filter`, `faiss_index_path`

### `agent/core_agent.py`
- Class `MultiAgentOrchestrator`
- Method `async process(query: str, context: dict) -> dict`
- Reads architecture type from config (sequential / parallel / hierarchical)
- Calls agents in correct order, passes outputs as inputs to next agent
- Catches all exceptions, logs via `monitoring/langfuse_logger.py`
- Returns `{"response": ..., "confidence": ..., "escalated": bool, "trace_id": str}`

### `agent/prompts.py`
- Dict `SYSTEM_PROMPTS = {"agent_name": "..."}` populated from Section 2 system_prompt fields
- One entry per agent
- Supports variable injection: `format_prompt(name, **vars) -> str`

### `agent/memory.py`
- Class `SessionMemory`: stores last N turns in a list (default N=10)
- Class `LongTermMemory`: reads/writes to `data/feedback/feedback_store.json`
- Both expose `add(role, content)` and `get_history() -> list`

### `agent/planner.py`
- Class `TaskPlanner`
- Method `plan(query: str) -> list[str]` — breaks complex query into steps
- Each step is a string instruction passed to the orchestrator
- Only invoked when query complexity score > threshold

### `agent/agents/{agent_name}.py`  *(one per agent in Section 2)*
- Class `{AgentName}Agent`
- Method `async run(input: dict) -> dict`
- Uses system prompt from `prompts.py`
- Calls only the tools listed in `tools_used` via `tool_registry.py`
- Validates input fields match Section 2 `input` schema
- Returns dict matching Section 2 `output` schema
- On failure: follows `on_failure` setting from Section 2

### `tools/tool_registry.py`
- Dict `TOOL_REGISTRY = {"tool_name": {"fn": callable, "description": str, "schema": dict}}`
- Populated from Section 3
- Method `get_tool(name) -> callable`
- Method `list_tools_for_agent(agent_name) -> list`

### `tools/tool_search.py`
- Embeds all tool descriptions at startup
- Method `find_best_tool(query: str, top_k=3) -> list[str]` — returns tool names

### `tools/implementations/{tool_name}.py`  *(one per tool in Section 3)*
- Single async function `async {tool_name}(**kwargs) -> dict`
- Validates required parameters from Section 3
- Implements the integration type (db query / REST call / FAISS search / file read)
- Returns `{"status": "ok"|"error", "data": ..., "error_msg": str|None}`

### `tool_retrieval/document_loader.py`
- `load_documents(folder: str) -> list[dict]` — reads all files in `knowledge/raw/`
- Supports: PDF (via pdfplumber), TXT, JSON, CSV, MD

### `tool_retrieval/chunker.py`
- `chunk_documents(docs: list, chunk_size: int, overlap: int) -> list[dict]`
- Each chunk: `{"text": str, "source": str, "chunk_id": str, "metadata": dict}`

### `tool_retrieval/embedder.py`
- `build_index(chunks: list) -> None` — embeds and saves to `knowledge/faiss_index/`
- Uses model from Section 4 `knowledge_base.embedding_model`

### `tool_retrieval/retriever.py`
- `retrieve(query: str, top_k: int) -> list[dict]` — returns top-k chunks with scores

### `mcp/server.py`
- Exposes each tool from `tool_registry.py` as an MCP endpoint
- Logs all calls to `logs/mcp_events.log`

### `mcp/client.py`
- `async call_tool(name: str, params: dict) -> dict`
- Used by agents instead of calling tools directly (decoupled)

### `policy_rlhf/policy_checker.py`
- `check(agent_name: str, action: dict) -> bool` — validates against `data/policy/policy.json`
- Returns `False` + reason if policy violated

### `policy_rlhf/feedback_collector.py`
- `collect(trace_id: str, rating: int, comment: str) -> None`
- Appends to `data/feedback/feedback_store.json`

### `policy_rlhf/policy_updater.py`
- `summarise_feedback(last_n=100) -> str` — reads feedback_store, returns summary
- `suggest_prompt_edits(agent_name: str) -> str` — proposes prompt improvements

### `safety/guardrails.py`
- `check_input(text: str) -> {"safe": bool, "issues": list}`
- `check_output(text: str) -> {"safe": bool, "issues": list}`
- Runs: PII detection, prompt injection patterns, toxicity keywords
- All toggleable via config (`block_pii`, `block_prompt_injection`, `check_output_toxicity`)

### `monitoring/langfuse_logger.py`
- `log_trace(trace_id, agent, input, output, latency_ms, error=None)`
- Writes to Langfuse if `LANGFUSE_API_KEY` set, else writes to `logs/interactions.log`

### `evaluation/deepeval_harness.py`
- Reads `data/evaluation/eval_rubric.json`
- Runs each test case through the full agent pipeline
- Scores with metrics from `deepeval_metrics.py`
- Writes results to `logs/eval.log`

### `ui/app.py`
- Streamlit entrypoint (`streamlit run ui/app.py`)
- On first load: loads config, initialises `MultiAgentOrchestrator`, builds the in-memory FAISS
  index from `knowledge/raw/` if `knowledge_base.enabled` is true — all cached in
  `st.session_state` / `st.cache_resource` so it only runs once per session
- Renders a chat-style interface (`st.chat_input` / `st.chat_message`) that calls
  `orchestrator.process(query, context)` and streams the response back
- Sidebar: shows trace_id, confidence, escalation status, and a thumbs-up/down + comment box
  wired to `policy_rlhf/feedback_collector.py`
- No routes, no ports to expose beyond the Streamlit server itself (default `8501`)

### `ui/components.py`
- Small reusable render helpers: chat bubble, source/citation expander for FAISS retrieval
  results, escalation banner
- Pure functions that take data and call `st.*` — no business logic

### `ui/state.py`
- Thin wrapper around `st.session_state` for: conversation history, last `trace_id`,
  last escalation flag
- `init_state()`, `append_turn(role, content)`, `get_history() -> list`

### `deployment/Dockerfile`
- Base: `python:3.11-slim`
- Copies code, installs `requirements.txt`, exposes port 8501
- CMD: `streamlit run ui/app.py --server.port 8501 --server.address 0.0.0.0`

### `deployment/docker-compose.yml`
- Services: `app` (the Streamlit UI) only — no database service
- Mounts: `./logs`, `./knowledge`, `./data`
- Env vars loaded from `.env`

### `docs/agent_design.md`
- Auto-generated from Section 2: agent names, roles, input/output schemas, flow diagram (ASCII)

### `docs/problem_framing.md`
- Auto-generated from Section 1: problem, users, metrics, constraints

### `data/policy/policy.json`
- JSON array of rules: `[{"rule": "...", "applies_to": ["agent_name"], "action": "block|warn"}]`
- Pre-populated from Section 4 safety settings + any Section 2 `on_failure` rules

### `data/evaluation/eval_rubric.json`
- JSON array: `[{"id": "TC001", "input": "...", "expected": "...", "metrics": [...]}]`
- Pre-populated from Section 4 `evaluation.test_cases`

### `requirements.txt`
- Auto-generated based on Section 4 choices:
  - Always: `streamlit`, `python-dotenv`, `anthropic`, `openai`
  - If knowledge_base enabled: `faiss-cpu`, `sentence-transformers`, `pdfplumber`
  - If langfuse: `langfuse`
  - If deepeval: `deepeval`
- No database driver is ever added — FAISS is in-memory only, no `sqlalchemy`/`psycopg2` etc.

### `.env.example`
```
LLM_API_KEY=
LLM_MODEL=claude-3-5-sonnet-20241022
LANGFUSE_API_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
LOG_LEVEL=INFO
```

---

## SECTION 7 — ARCHITECTURE FLOW
> Describe how agents connect. The LLM will wire `core_agent.py` accordingly.

```yaml
architecture: "sequential"    # sequential | parallel | hierarchical | hybrid

flow:
  # sequential example:
  # - step: 1
  #   agent: "router_agent"
  #   passes_output_to: "retrieval_agent"
  # - step: 2
  #   agent: "retrieval_agent"
  #   passes_output_to: "response_agent"
  # - step: 3
  #   agent: "response_agent"
  #   is_final: true

  - step: 1
    agent: ""
    passes_output_to: ""
  - step: 2
    agent: ""
    passes_output_to: ""
  - step: 3
    agent: ""
    is_final: true

escalation:
  trigger: ""               # e.g. "confidence < 0.6 OR priority == critical"
  escalate_to: "human"      # "human" | "senior_agent" | "email"
```

---

## SECTION 8 — CODE GENERATION PROMPT
> Copy everything above (Sections 1–7 filled) + paste this prompt to an LLM.

```
PROMPT TO LLM:
==============
You are a senior AI engineer. Using the project requirements, agents, tools,
and configuration defined in Sections 1–7 of this blueprint, generate complete,
runnable Python code for every file listed in Section 5.

Rules:
1. Follow every file contract in Section 6 exactly.
2. Use the agent names, tool names, fields, and system prompts from Sections 2–3 verbatim.
3. All agent files must validate input/output schemas from Section 2.
4. All tool files must implement the integration type from Section 3.
5. Wire agents in core_agent.py according to Section 7 flow.
6. safety/guardrails.py must apply Section 4 safety settings.
7. Generate requirements.txt based on Section 4 choices only.
8. Every file must import from config.py — no hardcoded values.
9. Every function must have a docstring.
10. Write clean, minimal, production-ready Python.

Generate each file in order, labelled with its path.
Start with config.py, then requirements.txt, then .env.example,
then agent/, tools/, ui/, safety/, monitoring/, evaluation/, deployment/.

Note: this project uses no external database. All retrieval/context storage is an
in-memory FAISS index, and the only user-facing surface is the Streamlit app in ui/.
```

---

## EXAMPLE — FILLED FOR: Customer Support AI

> This shows what a filled blueprint looks like. Delete this section before using as your template.

```yaml
# SECTION 1
project_name: "customer_support_ai"
business_problem: "Reduce ticket resolution from 4 hours to 30 minutes"
domain: "e-commerce"
primary_users: "support agents, customers"
success_metrics:
  - "80% tickets resolved without escalation"
  - "< 30s end-to-end response"
  - "CSAT >= 4.5/5"
constraints:
  - "GDPR compliant"
  - "No PII in logs"

# SECTION 2
agents:
  - name: "router_agent"
    role: "Classifies ticket and assigns priority"
    input:
      - field: "message"
        type: "string"
        description: "Raw customer message"
      - field: "customer_id"
        type: "string"
        description: "Customer account ID"
    output:
      - field: "category"
        type: "string"
        description: "billing | technical | account | shipping"
      - field: "priority"
        type: "string"
        description: "critical | high | medium | low"
      - field: "sentiment"
        type: "string"
        description: "positive | neutral | negative"
    system_prompt: |
      You are a support ticket router. Classify the ticket category,
      assign priority based on urgency, and detect customer sentiment.
      Return only the JSON fields asked. Be concise.
    tools_used:
      - "get_customer_info"
    on_failure: "escalate"

  - name: "response_agent"
    role: "Generates empathetic, accurate support response"
    input:
      - field: "message"
        type: "string"
        description: "Customer message"
      - field: "category"
        type: "string"
        description: "Ticket category from router"
      - field: "kb_results"
        type: "list"
        description: "Relevant KB articles"
    output:
      - field: "response"
        type: "string"
        description: "Final response to send to customer"
      - field: "escalate"
        type: "bool"
        description: "True if human review needed"
    system_prompt: |
      You are an empathetic support agent. Use the KB articles to answer
      accurately. Keep responses under 200 words. Warm, professional tone.
      If unsure, set escalate to true.
    tools_used:
      - "search_knowledge_base"
      - "create_crm_ticket"
    on_failure: "default_response"

# SECTION 3
tools:
  - name: "get_customer_info"
    description: "Fetch customer account details from CRM"
    used_by: ["router_agent"]
    parameters:
      - name: "customer_id"
        type: "string"
        required: true
        description: "CRM customer ID"
    returns: "dict with name, email, account_tier, ticket_history"
    integration: "rest_api"
    rate_limit: "500/hour"

  - name: "search_knowledge_base"
    description: "Semantic search over support articles"
    used_by: ["response_agent"]
    parameters:
      - name: "query"
        type: "string"
        required: true
        description: "Natural language query"
      - name: "top_k"
        type: "int"
        required: false
        description: "Number of results (default 3)"
    returns: "list of dicts with title, content, relevance_score"
    integration: "faiss"
    rate_limit: "none"

  - name: "create_crm_ticket"
    description: "Create or update ticket in CRM system"
    used_by: ["response_agent"]
    parameters:
      - name: "customer_id"
        type: "string"
        required: true
        description: "Customer ID"
      - name: "category"
        type: "string"
        required: true
        description: "Ticket category"
      - name: "priority"
        type: "string"
        required: true
        description: "Ticket priority"
    returns: "dict with ticket_id and status"
    integration: "rest_api"
    rate_limit: "100/hour"

# SECTION 4
llm:
  model: "claude-3-5-sonnet-20241022"
  temperature: 0.5
  max_tokens: 1500

knowledge_base:
  enabled: true
  source_folder: "./knowledge/raw/"
  file_types: ["pdf", "txt"]
  chunk_size: 512
  overlap: 50
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  vector_store: "faiss"

safety:
  block_pii: true
  block_prompt_injection: true
  check_output_toxicity: true
  custom_blocked_topics: ["competitor names"]

evaluation:
  framework: "deepeval"
  metrics: ["correctness", "relevance", "coherence"]
  test_cases:
    - input: "I can't log in to my account"
      expected: "account category, high priority, include password reset steps"
    - input: "Where is my order #12345?"
      expected: "shipping category, medium priority, include tracking info"

monitoring:
  provider: "langfuse"
  log_level: "INFO"

ui:
  framework: "streamlit"
  port: 8501
  auth: "none"

deployment:
  platform: "docker"
  replicas: 3
  memory: "4Gi"
  cpu: "1000m"

# SECTION 7
architecture: "sequential"
flow:
  - step: 1
    agent: "router_agent"
    passes_output_to: "response_agent"
  - step: 2
    agent: "response_agent"
    is_final: true

escalation:
  trigger: "escalate == true OR priority == critical"
  escalate_to: "human"
```
