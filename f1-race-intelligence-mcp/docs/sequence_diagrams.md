# PitWallAI — Sequence Diagrams

## 1. MCP Query — Full Pipeline

```
Client          MCP Server       Router          Agent           OpenF1 API      Ollama LLM
  │                │               │               │                │               │
  │ POST /mcp/query│               │               │                │               │
  │───────────────>│               │               │                │               │
  │                │ route_request │               │                │               │
  │                │──────────────>│               │                │               │
  │                │               │ resolve_intent│               │               │
  │                │               │ (registry)    │               │               │
  │                │               │               │                │               │
  │                │               │ invoke agent  │                │               │
  │                │               │──────────────>│                │               │
  │                │               │               │ GET /laps      │               │
  │                │               │               │───────────────>│               │
  │                │               │               │ lap data       │               │
  │                │               │               │<───────────────│               │
  │                │               │               │ GET /stints    │               │
  │                │               │               │───────────────>│               │
  │                │               │               │ stint data     │               │
  │                │               │               │<───────────────│               │
  │                │               │               │ ollama.chat()  │               │
  │                │               │               │───────────────────────────────>│
  │                │               │               │ reasoning JSON │               │
  │                │               │               │<───────────────────────────────│
  │                │               │ agent result  │                │               │
  │                │               │<──────────────│                │               │
  │                │               │ validate +    │                │               │
  │                │               │ guardrails    │                │               │
  │                │ MCPResponse   │               │                │               │
  │                │<──────────────│               │                │               │
  │ 200 response   │               │               │                │               │
  │<───────────────│               │               │                │               │
```

## 2. RAG Retrieval — Race Engineer Agent

```
Race Engineer    RAG Retriever    Vector Store     Embedding Model
    │                │                │                │
    │ retrieve_regs  │                │                │
    │ (query)        │                │                │
    │───────────────>│                │                │
    │                │ embed_query()  │                │
    │                │───────────────────────────────>│
    │                │ query vector   │                │
    │                │<───────────────────────────────│
    │                │ store.search() │                │
    │                │───────────────>│                │
    │                │ top-k chunks   │                │
    │                │<───────────────│                │
    │ passages       │                │                │
    │<───────────────│                │                │
    │                │                │                │
    │ generate_command(situation, passages, query)     │
    │──────────────────────────────────────────────>  │
    │ (Gemma 2 via Ollama)                            │
    │<──────────────────────────────────────────────  │
```

## 3. Monte Carlo Strategy Simulation

```
Strategy Agent    Monte Carlo Engine    OpenF1 API
    │                   │                   │
    │ GET /stints        │                   │
    │───────────────────────────────────────>
    │ stint data         │                   │
    │<───────────────────────────────────────
    │ GET /laps          │                   │
    │───────────────────────────────────────>
    │ lap data           │                   │
    │<───────────────────────────────────────
    │                    │                   │
    │ compare_strategies(candidates, laps, base_time)
    │──────────────────>│                   │
    │                   │ simulate_race() x N│
    │                   │ (500 iterations)   │
    │                   │ per strategy       │
    │                   │                   │
    │ ranked strategies  │                   │
    │<──────────────────│                   │
    │                   │                   │
    │ ollama.chat(strategy_model, data)      │
    │──────────────────────────────────────>│ (Llama 3.1)
    │ strategic reasoning                   │
    │<──────────────────────────────────────│
```

## 4. Guardrails Validation Pipeline

```
Agent Output    Validators    Hallucination Guard    Policy Constraints    Confidence Check
    │               │                │                      │                    │
    │ raw response  │                │                      │                    │
    │──────────────>│                │                      │                    │
    │               │ guard_llm_output                      │                    │
    │               │───────────────>│                      │                    │
    │               │ scan patterns  │                      │                    │
    │               │ penalise conf  │                      │                    │
    │               │<───────────────│                      │                    │
    │               │ validate_strategy_policy              │                    │
    │               │──────────────────────────────────────>│                    │
    │               │ check compounds, pit stops            │                    │
    │               │<──────────────────────────────────────│                    │
    │               │ check_confidence                      │                    │
    │               │───────────────────────────────────────────────────────────>│
    │               │ warn if below threshold               │                    │
    │               │<───────────────────────────────────────────────────────────│
    │ validated     │                │                      │                    │
    │<──────────────│                │                      │                    │
```

## 5. Observability — Span and Metric Recording

```
Tool Dispatcher    Tracer    Prometheus    Arize Phoenix
    │               │            │               │
    │ start_span    │            │               │
    │──────────────>│            │               │
    │ execute tool  │            │               │
    │               │            │               │
    │ record metric │            │               │
    │───────────────────────────>│               │
    │ tool_call_counter.inc()    │               │
    │ tool_latency.observe()     │               │
    │               │            │               │
    │ end_span      │            │               │
    │──────────────>│            │               │
    │               │ export span│               │
    │               │───────────────────────────>│
    │               │ (OTLP gRPC)│               │
```
