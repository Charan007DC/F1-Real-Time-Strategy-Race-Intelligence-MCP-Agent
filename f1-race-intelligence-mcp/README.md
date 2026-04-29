# PitWallAI — Real-Time Multi-Agent F1 Strategy Intelligence MCP Platform

A production-grade, multi-agent F1 race strategy intelligence system built on the Model Context Protocol (MCP). Runs entirely on a local laptop using API-backed open models — no local GPU or model serving required. All outputs are grounded in live OpenF1 data, FastF1 historical replay, and FIA regulation documents.

---

## Architecture

```
User Query → MCP Server (FastAPI) → Intent Router → 5 LangGraph Agents → Guardrails → Response
                                                           ↓
                                               OpenF1 API + FastF1 + RAG (FIA Regs)
                                                           ↓
                                               model_gateway.py
                                               ┌─────────────────────────────┐
                                               │  1. Groq (primary)          │
                                               │  2. Together AI (fallback)  │
                                               │  3. HuggingFace (fallback)  │
                                               └─────────────────────────────┘
```

See [docs/architecture.md](docs/architecture.md) for the full component diagram.

---

## Models

| Agent | Primary Model (Groq) | Fallback (Together AI) |
|-------|---------------------|----------------------|
| Telemetry Intelligence | deepseek-r1-distill-llama-70b | deepseek-ai/DeepSeek-R1 |
| Strategy Decision | llama-3.1-70b-versatile | meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo |
| Opponent Intelligence | qwen-qwq-32b | Qwen/Qwen2.5-72B-Instruct-Turbo |
| Event Prediction | mixtral-8x7b-32768 | mistralai/Mixtral-8x7B-Instruct-v0.1 |
| Race Engineer | gemma2-9b-it | google/gemma-2-9b-it |

All models are open-weight. No OpenAI APIs used.

---

## Setup

### 1. Python environment

```bash
git clone <repo>
cd f1-race-intelligence-mcp

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Edit `.env` and add at least one provider key:

```env
# Free tier — fastest, recommended primary
GROQ_API_KEY=your_key_here        # https://console.groq.com

# Fallback
TOGETHER_API_KEY=your_key_here    # https://api.together.xyz

# Optional second fallback
HUGGINGFACE_API_KEY=your_key_here # https://huggingface.co/settings/tokens
```

### 3. Run

```bash
python run_local.py
```

The server starts at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs` for the interactive API explorer.

### 4. Ingest FIA regulations (optional but recommended)

Place FIA Sporting/Technical Regulation PDFs in `./data/regulations/`, then:

```bash
python -m rag.ingestion
```

---

## Usage

### Query the MCP endpoint

```bash
curl -X POST http://127.0.0.1:8000/mcp/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Analyze tire degradation and recommend pit window",
    "session_id": "race-001",
    "context": {
      "session_key": 9158,
      "driver_number": 1,
      "total_laps": 57,
      "circuit": "silverstone"
    }
  }'
```

### Undercut analysis

```bash
curl -X POST http://127.0.0.1:8000/mcp/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Should we undercut the car ahead? Assess threat level.",
    "context": {
      "session_key": 9158,
      "driver_number": 1,
      "target_driver_number": 44,
      "total_laps": 57,
      "circuit": "silverstone"
    }
  }'
```

### Safety car prediction

```bash
curl -X POST http://127.0.0.1:8000/mcp/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the safety car risk for the remaining race?",
    "context": {
      "session_key": 9158,
      "current_lap": 30,
      "total_laps": 57,
      "circuit": "silverstone"
    }
  }'
```

---

## Agent Flow

```
1. POST /mcp/query arrives
2. Router resolves intent keywords → selects matching agents
3. Each agent runs its LangGraph pipeline:
   a. Fetch nodes  — live OpenF1 API calls
   b. Compute nodes — Monte Carlo / threat scoring / risk modelling
   c. Reason node  — model_gateway.chat() with provider failover
4. Guardrails validate each response:
   - Hallucination detection (regex + confidence penalty)
   - Pydantic schema validation
   - FIA policy compliance (2-compound rule, mandatory pit stop)
   - Confidence threshold check
5. Observability records OTel spans and Prometheus metrics
6. Aggregated MCPResponse returned to caller
```

---

## Model Gateway

`model_gateway.py` is the single LLM abstraction layer. All five agents call `chat(agent_role, messages)` — the gateway handles:

- Provider selection based on `PROVIDER_PRIORITY` env var
- Automatic failover: if Groq fails (rate limit, outage), tries Together AI, then HuggingFace
- Per-provider retry with exponential backoff on 429/5xx
- JSON extraction from model responses (handles markdown fences, embedded JSON)
- Latency and provider metadata attached to every response

To override a model for a specific agent, set the env var:

```env
STRATEGY_MODEL=together::meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo
```

---

## Testing

### Unit tests (no external dependencies)

```bash
pytest tests/unit/ -v
```

Includes `test_model_gateway.py` which tests provider failover logic with mocked HTTP calls.

### Integration tests (requires live OpenF1 API)

```bash
pytest tests/integration/ -v
```

### Race replay evaluation (downloads FastF1 data on first run)

```bash
pytest tests/evaluation/ -v
```

### Full suite with coverage

```bash
pytest --cov=. --cov-report=html
```

---

## Observability

### Prometheus metrics

Scraped from `http://127.0.0.1:8000/metrics`. Key metrics:

| Metric | Description |
|--------|-------------|
| `pitwall_agent_calls_total` | Agent invocations by status |
| `pitwall_agent_latency_seconds` | Agent execution time |
| `pitwall_tool_calls_total` | Tool invocations by status |
| `pitwall_tool_latency_seconds` | Tool execution latency |
| `pitwall_last_response_confidence` | Confidence score per agent |
| `pitwall_rag_retrievals_total` | RAG retrieval count |

Each response also includes `provider` and `model` fields showing which provider served the request.

### Arize Phoenix traces (optional)

```bash
pip install arize-phoenix openinference-instrumentation-langchain
python -m phoenix.server.main    # opens UI at http://localhost:6006
```

Then set `PHOENIX_ENABLED=true` in `.env` and restart.

---

## Configuration

Key environment variables (full list in `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | — | Groq API key (primary provider) |
| `TOGETHER_API_KEY` | — | Together AI key (fallback) |
| `HUGGINGFACE_API_KEY` | — | HuggingFace key (optional fallback) |
| `PROVIDER_PRIORITY` | `groq,together,huggingface` | Failover order |
| `TELEMETRY_MODEL` | `groq::deepseek-r1-distill-llama-70b` | Telemetry agent model |
| `STRATEGY_MODEL` | `groq::llama-3.1-70b-versatile` | Strategy agent model |
| `OPPONENT_MODEL` | `groq::qwen-qwq-32b` | Opponent agent model |
| `EVENT_MODEL` | `groq::mixtral-8x7b-32768` | Event prediction model |
| `ENGINEER_MODEL` | `groq::gemma2-9b-it` | Race engineer model |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | Embedded ChromaDB directory |
| `CONFIDENCE_THRESHOLD` | `0.65` | Minimum response confidence |

---

## Project Structure

```
f1-race-intelligence-mcp/
├── run_local.py             ← main entry point
├── model_gateway.py         ← unified LLM provider abstraction + failover
├── mcp_server/              ← FastAPI server, router, registry
├── agents/
│   ├── telemetry_agent/     ← DeepSeek-R1 telemetry analysis
│   ├── strategy_agent/      ← Llama 3.1 + Monte Carlo engine
│   ├── opponent_intel_agent/← Qwen2.5 threat modelling
│   ├── event_prediction_agent/ ← Mixtral risk modelling
│   └── race_engineer_agent/ ← Gemma 2 + RAG commands
├── tools/                   ← OpenF1 API clients and analysis tools
├── rag/                     ← Ingestion, chunking, embeddings, retrieval
├── guardrails/              ← Hallucination guard, schema checks, policy
├── observability/           ← Tracing, metrics, logging
├── tests/
│   ├── unit/                ← Pure unit tests (incl. gateway failover tests)
│   ├── integration/         ← Live OpenF1 API tests
│   └── evaluation/          ← FastF1 race replay evaluations
├── docs/                    ← Architecture and sequence diagrams
├── data/                    ← Created at runtime
│   ├── chroma/              ← Embedded vector DB
│   ├── fastf1_cache/        ← FastF1 session cache
│   └── regulations/         ← Place FIA PDFs here
├── .env.example
├── requirements.txt
└── pytest.ini
```
