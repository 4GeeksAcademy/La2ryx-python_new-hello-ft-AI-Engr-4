# ☕ Inventory Agent — AI-Powered Coffee Shop Stock Assistant

An **AI-powered inventory management assistant** for a coffee shop supply business. The solution combines a **FastAPI REST API** with a **manually implemented AI agent loop** that uses tool calling to manage inventory through natural language conversations.

> **Built entirely in pure Python** — no LangChain, no LlamaIndex, no AutoGen, no CrewAI.

---

## 🎯 Overview

Carla (the AI agent) can help you:

- 📋 **View inventory** — See all products and current stock levels
- ➕ **Add products** — Register new items with their quantities
- 📦 **Update stock** — Add or remove stock using deltas
- ⚠️ **Get low-stock alerts** — Find products running low before they run out

<div style="display: flex; gap: 12px; flex-wrap: wrap;">
  <img src="assets/screenshot-carla.png" alt="Carla CLI demo" width="360">
  <img src="assets/screenshot-swagger.png" alt="FastAPI Swagger documentation" width="360">
</div>

## 🏗 Architecture

```text
┌──────────────┐
│    Carla     │
│ CLI Requests │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   AI Agent   │
│  agent.py    │
└──────┬───────┘
       │ Tool Calls (HTTP)
       ▼
┌──────────────┐
│ FastAPI API  │
│   app.py     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ products.csv │
└──────────────┘
```

### Agent Loop

```text
Observe  →  Receive user input
   ↓
Think    →  Send history + tool defs to LLM
   ↓
Act      →  Execute selected tool
   ↓
Update   →  Inject tool result back into context
   ↓
Repeat   →  Continue until final response
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.15+** and **[uv](https://docs.astral.sh/uv/)** (package manager)
- An **OpenAI-compatible API key** (OpenAI, OpenRouter, GitHub Models, etc.)

### 1. Setup

```bash
# Install dependencies
uv sync

# Set your API key
echo 'OPENAI_API_KEY=sk-your-key-here' > .env

# For non-OpenAI providers (e.g., OpenRouter), also set:
echo 'OPENAI_BASE_URL=https://openrouter.ai/api/v1' >> .env
echo 'OPENAI_MODEL=openai/gpt-4o-mini' >> .env
```

### 2. Start the API server

```bash
uv run uvicorn api.app:app --reload
```

### 3. Start Carla (in another terminal)

```bash
uv run python3 agent.py
```

### 4. Chat with Carla

```
╔══════════════════════════════════════════╗
║  ☕  Carla — Coffee Shop Inventory        ║
║       AI-Powered Stock Assistant          ║
╚══════════════════════════════════════════╝

Commands:  type your request, or 'exit' to quit.

Carla > what's in stock?
```

---

## 🔧 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/inventory` | List all products |
| `POST` | `/inventory` | Create a new product |
| `PATCH` | `/inventory/{id}` | Update stock using delta |
| `GET` | `/inventory/alerts?threshold=10` | Low-stock alerts |
| `GET` | `/health` | Health check |

### Example API calls

```bash
# List inventory
curl http://localhost:8000/inventory

# Add a product
curl -X POST http://localhost:8000/inventory \
  -H "Content-Type: application/json" \
  -d '{"name": "Oat Milk", "quantity": 25, "unit": "liters"}'

# Update stock (+ restock / - sell)
curl -X PATCH http://localhost:8000/inventory/1 \
  -H "Content-Type: application/json" \
  -d '{"delta": -5}'

# Low-stock alerts
curl "http://localhost:8000/inventory/alerts?threshold=5"
```

---

## 🧪 Running Tests

```bash
# Start the API server first
uv run uvicorn api.app:app --reload

# In another terminal, run the test suite
uv run python3 test_api.py
```

---

## 📁 Project Structure

```text
inventory-agent/
├── api/
│   ├── app.py              # FastAPI REST API
│   └── logger.py           # Conversation logging
├── data/
│   ├── products.csv         # Inventory storage (CSV)
│   └── conversation_log.csv # Agent conversation log
├── agent.py                 # AI agent with tool-calling loop
├── test_api.py              # Automated test suite
├── progress.md              # Project plan & checklist
├── progress.py              # Progress tracker script
├── .env                     # API key configuration
├── pyproject.toml           # Project metadata & dependencies
└── README.md                # This file
```

---

## 🛠 Technical Details

### Dependencies

- **FastAPI** — REST API framework
- **OpenAI Python SDK** — LLM chat completions with function calling
- **Requests** — HTTP client for tool calls
- **python-dotenv** — Environment variable management
- **Uvicorn** — ASGI server

### Data Persistence

- Products are stored in `data/products.csv` with columns: `id`, `name`, `quantity`, `unit`
- Conversations are append-only logged to `data/conversation_log.csv` with columns: `actor`, `message`, `tool_call`, `timestamp`

### Error Handling

- API returns proper HTTP status codes (200, 201, 400, 404, 422, 500)
- Agent handles connection errors, missing products, and negative stock gracefully
- Test suite covers edge cases (non-existent products, invalid types, missing fields)
