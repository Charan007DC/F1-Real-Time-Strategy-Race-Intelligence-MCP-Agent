# 🏎️ PitWallAI — Real-Time Multi-Agent F1 Strategy Intelligence MCP Platform

> AI-powered Formula 1 race strategy intelligence built with **MCP + Multi-Agent Systems + RAG + Guardrails + Observability**

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-MCP-green)
![React](https://img.shields.io/badge/Frontend-React+TypeScript-61dafb)
![LangGraph](https://img.shields.io/badge/Agents-LangGraph-orange)
![Groq](https://img.shields.io/badge/Models-Groq-purple)
![Status](https://img.shields.io/badge/Status-Stable%20Checkpoint-success)

---

## 🚀 Overview

PitWallAI is a **real-time Formula 1 race intelligence system** that uses:

- **Model Context Protocol (MCP)**
- **5-agent orchestration**
- **Retrieval-Augmented Generation (RAG)**
- **Live OpenF1 telemetry**
- **Multi-provider model routing (Groq/Together/HF)**
- **Guardrails + observability**
- **React pit-wall dashboard**

It analyzes:

✅ Pit strategy  
✅ Tire degradation  
✅ Undercut/overcut windows  
✅ Safety car risk  
✅ Rival threat modeling  
✅ FIA regulation compliance  
✅ AI race engineer recommendations  

---

# 🧠 Architecture

```text
Driver Query
   ↓
MCP Server (FastAPI)
   ↓
Intent Router
   ↓
5 Specialized Agents
   ├── Telemetry Intelligence
   ├── Strategy Decision
   ├── Opponent Intelligence
   ├── Event Prediction
   └── Race Engineer
   ↓
OpenF1 + FastF1 + FIA RAG
   ↓
Model Gateway
(Groq → Together → HuggingFace Failover)
   ↓
Guardrails + Observability
   ↓
Strategy Response
```

---

# 🤖 Multi-Agent System

| Agent | Function | Model |
|---|---|---|
| Telemetry Intelligence | Pace, ERS, tire degradation | DeepSeek-R1 |
| Strategy Decision | Pit windows, undercut, Monte Carlo | Llama 3.1 |
| Opponent Intelligence | Rival threat prediction | Qwen2.5 |
| Event Prediction | Safety car + incident risk | Mixtral |
| Race Engineer | Regulation-aware strategy assistant | Gemma 2 |

---

# ⚡ Key Features

## Real-Time Race Strategy Intelligence
- Live telemetry analysis
- Pit-stop recommendations
- Stint optimization
- Dynamic undercut detection

## Multi-Agent Reasoning
- Specialized cooperating agents
- Provider failover
- Confidence scoring
- Explainable reasoning outputs

## MCP + Tooling
Registered tools include:
- analyze_pace
- analyze_tire_degradation
- compute_pit_window
- detect_undercut_opportunity
- get_weather_summary
- get_incidents
- validate_strategy_legality
- vector_search (FIA regulations)

---

# 🖥️ React Pit Wall Dashboard

Features:
- Live race control dashboard
- Telemetry visualizations
- Strategy intelligence cards
- Track map
- AI race engineer copilot
- Multi-agent insight panels

---

# 🔁 Model Gateway Failover

```text
Primary: Groq
Fallback: Together AI
Fallback: HuggingFace
```

Automatic:
- Rate-limit handling
- Exponential backoff
- Provider failover
- Structured JSON extraction

No OpenAI dependency.

---

# 🛡️ Reliability / Guardrails

Implemented:
- Hallucination detection
- Schema validation
- FIA rule compliance checks
- Runtime payload hardening
- Error boundaries
- Query orchestration
- Crash isolation
- Stability verification audit

---

# 📊 Observability
Includes:
- Prometheus metrics
- Phoenix tracing
- Agent confidence telemetry
- Tool latency metrics
- Crash diagnostics

---

# 📂 Project Structure

```bash
f1-race-intelligence-mcp/
├── mcp_server/
├── agents/
├── tools/
├── rag/
├── guardrails/
├── observability/
├── frontend/
├── tests/
├── docs/
├── model_gateway.py
└── run_local.py
```

---

# ⚙️ Setup

## Clone
```bash
git clone https://github.com/Charan007DC/F1-Real-Time-Strategy-Race-Intelligence-MCP-Agent.git
cd F1-Real-Time-Strategy-Race-Intelligence-MCP-Agent
```

## Backend
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_local.py
```

API:
```bash
http://127.0.0.1:8000/docs
```

---

## Frontend
```bash
cd frontend
npm install
npm run dev
```

---

# 🔑 Configure API Keys

```env
GROQ_API_KEY=
TOGETHER_API_KEY=
HUGGINGFACE_API_KEY=
```

---

# 🧪 Testing

```bash
pytest tests/unit -v
pytest tests/integration -v
pytest tests/evaluation -v
```

---

# 📈 Example MCP Query

```bash
POST /mcp/query
```

```json
{
 "query":"Analyze tire degradation and recommend pit window",
 "context":{
   "session_key":9158,
   "driver_number":1,
   "circuit":"silverstone"
 }
}
```

---

# 🔬 Concepts Covered
✔ MCP  
✔ RAG  
✔ Multi-Agent Systems  
✔ Guardrails  
✔ Observability  
✔ Testing  
✔ API Failover  
✔ Real-Time Telemetry Intelligence

---

# 🏁 Current Status
Stable checkpoint achieved:
- Runtime crash hardening complete
- Data hydration fixes complete
- React dashboard stabilized
- Verification audit completed

Upcoming:
- Advanced replay benchmarking
- Deeper race simulation
- Expanded track intelligence

---

# 📸 Demo
<img width="1920" height="1080" alt="Screenshot 2026-04-29 153820" src="https://github.com/user-attachments/assets/c28a7fef-8012-4e23-92cf-1764c1542e7d" />
<img width="1920" height="1080" alt="Screenshot 2026-04-29 160414" src="https://github.com/user-attachments/assets/0f50c371-0c51-4641-9035-2da3cb3ba6f1" />
<img width="1920" height="1080" alt="Screenshot 2026-04-29 154151" src="https://github.com/user-attachments/assets/2fedddd0-65d1-490f-a3e4-fbb5f92737e4" />
<img width="1920" height="1080" alt="Screenshot 2026-04-29 154307" src="https://github.com/user-attachments/assets/42d0ab87-47dd-4950-8e03-9bd12ae7b31e" />
<img width="1920" height="1080" alt="Screenshot 2026-04-29 160334" src="https://github.com/user-attachments/assets/351786bb-5bf4-419a-b816-0068c45922de" />
<img width="1920" height="1080" alt="Screenshot 2026-04-29 160618" src="https://github.com/user-attachments/assets/a69040a3-bf17-4292-8d78-2354845e38d0" />






- Dashboard overview
- Strategy intelligence screen
- Race engineer copilot

---

# 👨‍💻 Author
**Dhaksha Charan R**  
Machine Learning Engineer | Aspiring Data Scientist

GitHub:
https://github.com/Charan007DC

---

## ⭐ If you like this project, consider starring the repo.
