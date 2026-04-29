# PitWallAI — Architecture

## Overview

PitWallAI is a real-time multi-agent F1 strategy intelligence platform built on the Model Context Protocol (MCP). It routes natural language queries through a pipeline of five specialised agents, each backed by live OpenF1 data, FastF1 historical replay, FIA regulation RAG, and open-source LLMs served via Ollama.

---

## System Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                    MCP Server (FastAPI)                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │  Router  │→ │ Registry │→ │  Tool Dispatcher      │  │
│  └──────────┘  └──────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────┘
    │
    ▼ (intent-resolved agent selection)
┌─────────────────────────────────────────────────────────┐
│                  LangGraph Agent Layer                   │
│                                                         │
│  ┌──────────────────┐  ┌──────────────────────────┐    │
│  │ Telemetry Agent  │  │    Strategy Agent         │    │
│  │ (DeepSeek-R1)    │  │    (Llama 3.1)            │    │
│  └──────────────────┘  └──────────────────────────┘    │
│  ┌──────────────────┐  ┌──────────────────────────┐    │
│  │ Opponent Intel   │  │  Event Prediction Agent   │    │
│  │ (Qwen2.5)        │  │  (Mistral 7B)             │    │
│  └──────────────────┘  └──────────────────────────┘    │
│  ┌──────────────────────────────────────────────────┐   │
│  │         Race Engineer Agent (Gemma 2)            │   │
│  │         RAG + Regulations + Commands             │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
    │                           │
    ▼                           ▼
┌──────────────┐        ┌──────────────────┐
│  Tools Layer │        │   RAG Pipeline   │
│              │        │                  │
│ OpenF1 API   │        │ FIA Regulations  │
│ FastF1 Replay│        │ BGE Embeddings   │
│ Weather      │        │ Chroma / Qdrant  │
│ Race Control │        └──────────────────┘
└──────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                    Guardrails Layer                      │
│  Hallucination Guard │ Schema Checks │ Policy Constraints│
│  Confidence Thresholds │ FIA Compliance                  │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                  Observability Stack                     │
│  OpenTelemetry → Arize Phoenix (traces)                 │
│  Prometheus → Grafana (metrics)                         │
│  Structlog (structured JSON logs)                       │
└─────────────────────────────────────────────────────────┘
```

---

## Component Details

### MCP Server (`mcp_server/`)

| File | Responsibility |
|------|---------------|
| `server.py` | FastAPI app, endpoint definitions, startup |
| `router.py` | Intent resolution, agent orchestration, response aggregation |
| `registry.py` | Agent and tool registration (singleton) |
| `tool_dispatcher.py` | Tool execution with metrics and tracing |
| `config.py` | Pydantic-settings configuration |

### Agents (`agents/`)

Each agent is a LangGraph `StateGraph` with typed state, sequential nodes for data fetching, and a final reasoning node that calls an Ollama-served LLM.

| Agent | Primary Model (Groq) | Fallback (Together AI) | Primary Data Sources |
|-------|---------------------|----------------------|---------------------|
| Telemetry Intelligence | deepseek-r1-distill-llama-70b | deepseek-ai/DeepSeek-R1 | car_data, laps, stints, location |
| Strategy Decision | llama-3.1-70b-versatile | Meta-Llama-3.1-70B-Instruct-Turbo | pit, stints, intervals, position |
| Opponent Intelligence | qwen-qwq-32b | Qwen2.5-72B-Instruct-Turbo | position, intervals, championship |
| Event Prediction | mixtral-8x7b-32768 | Mixtral-8x7B-Instruct-v0.1 | race_control, weather, intervals |
| Race Engineer | gemma2-9b-it | google/gemma-2-9b-it | RAG + all above |

### Tools (`tools/`)

All tools call live OpenF1 REST API endpoints or perform computation on returned data. No mock data is used.

### RAG Pipeline (`rag/`)

1. **Ingestion**: PDF/text documents → `pypdf` extraction → chunking
2. **Chunking**: Sentence-boundary-aware overlapping chunks (512 chars, 64 overlap)
3. **Embeddings**: `BAAI/bge-small-en-v1.5` via FlagEmbedding
4. **Vector Store**: Embedded ChromaDB — runs in-process, persists to `./data/chroma`
5. **Retrieval**: Cosine similarity search, top-k results

### Guardrails (`guardrails/`)

- **Hallucination Guard**: Regex patterns detect fabricated/placeholder content; penalises confidence
- **Schema Checks**: Pydantic validation of tool outputs
- **Policy Constraints**: FIA regulation enforcement (2-compound rule, mandatory pit stop)
- **Confidence Thresholds**: Configurable threshold with warnings or hard rejection

### Observability (`observability/`)

- **Tracing**: OpenTelemetry spans for every agent invocation and tool call, exported to Arize Phoenix
- **Metrics**: Prometheus counters and histograms for tool calls, agent latency, confidence scores
- **Logging**: Structlog JSON output

---

## Data Flow

```
1. POST /mcp/query {query, context}
2. Router resolves intent → selects agents
3. Each agent:
   a. Fetches live data from OpenF1 API
   b. Runs computation (Monte Carlo, threat scoring, risk modelling)
   c. Calls Ollama LLM for reasoning
   d. Returns structured JSON
4. Guardrails validate each response
5. Observability records spans and metrics
6. Aggregated MCPResponse returned to caller
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI + Uvicorn |
| Agent Orchestration | LangGraph |
| LLM Abstraction | `model_gateway.py` — provider-agnostic with failover |
| Primary LLM Provider | Groq (free tier, fast inference) |
| Fallback Provider | Together AI |
| Optional Fallback | HuggingFace Inference API |
| LLM Models | DeepSeek-R1, Llama 3.1, Qwen2.5, Mixtral 8x7B, Gemma 2 |
| Embeddings | BAAI/bge-small-en-v1.5 (FlagEmbedding, runs locally) |
| Vector DB | ChromaDB embedded (in-process, persistent local directory) |
| Historical Data | FastF1 (local cache) |
| Live Data | OpenF1 REST API |
| Guardrails | Pydantic + custom validators |
| Tracing | OpenTelemetry + Arize Phoenix (optional local process) |
| Metrics | Prometheus (scraped from /metrics endpoint) |
| Logging | Structlog (JSON to stdout) |
| Testing | pytest + pytest-asyncio |
| Execution | Python venv / Conda — no containers, no local GPU required |
