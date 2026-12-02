# 📋 Project Plan — AI Basic Inventory Agent Loop

> **Auto-updating checklist.**  
> Use `uv run progress.py` to mark items as completed and update this file automatically.

---

## 🎯 Project Overview

An **AI-powered inventory management assistant** for a coffee shop supply business. The solution combines a **FastAPI REST API** with a **manually implemented AI agent loop** that uses tool calling to manage inventory through natural language conversations.

### Key Requirements
- **No agent frameworks** — pure Python, no LangChain/LlamaIndex/AutoGen/CrewAI
- **Observe → Think → Act → Update → Repeat** agent loop
- **CSV persistence** for products and conversation logs
- **CLI interface** named "Carla"

### Project Structure

```text
inventory-agent/
├── api/
│   └── app.py          # FastAPI REST API
├── data/
│   ├── products.csv          # Inventory storage
│   └── conversation_log.csv  # Conversation logging
├── agent.py                  # AI agent with tool-calling loop
├── requirements.txt          # Dependencies (or pyproject.toml)
├── .env                      # OPENAI_API_KEY
└── README.md                 # Project documentation
```

---

## ✅ Tasks

### Phase 1: Project Scaffold

- [x] **1.1** Delete boilerplate (`main.py`, `README.es.md`) and rename project in `pyproject.toml`
- [x] **1.2** Create directory structure (`api/`, `data/`)
- [x] **1.3** Add dependencies to `pyproject.toml` (fastapi, uvicorn, openai, requests, pydantic, python-dotenv)
- [x] **1.4** Create `.env` file with `OPENAI_API_KEY` placeholder
- [x] **1.5** Run `uv sync` to install all dependencies

### Phase 2: FastAPI Inventory API

- [x] **2.1** Create `data/products.csv` with initial seed data (Oat Milk, Arabica Beans, Vanilla Syrup)
- [x] **2.2** Implement `GET /inventory` — list all products
- [x] **2.3** Implement `POST /inventory` — create new product
- [x] **2.4** Implement `PATCH /inventory/{product_id}` — update stock via delta
- [x] **2.5** Implement `GET /inventory/alerts` — low-stock alerts with threshold param
- [x] **2.6** Add error handling (404, 400, 500) with proper HTTP status codes
- [x] **2.7** Verify API works with `uv run uvicorn api.app:app --reload`

### Phase 3: Conversation Logging

- [x] **3.1** Create `data/conversation_log.csv` with headers: `actor,message,tool_call,timestamp`
- [x] **3.2** Implement append-only logging function
- [x] **3.3** Ensure all user messages, agent responses, tool calls, and results are logged

### Phase 4: AI Agent Loop

- [x] **4.1** Define tool schemas (`list_inventory`, `add_product`, `update_stock`, `get_low_stock_alerts`)
- [x] **4.2** Implement API integration functions (HTTP calls to FastAPI)
- [x] **4.3** Implement conversation history management (in-memory)
- [x] **4.4** Implement the **Observe → Think → Act → Update → Repeat** loop
- [x] **4.5** Implement LLM call with tool definitions and conversation context
- [x] **4.6** Implement CLI interface ("Carla > " prompt)
- [x] **4.7** Wire up conversation logging throughout the agent
- [x] **4.8** Test agent from CLI with sample interactions

### Phase 5: Testing & Verification

- [x] **5.1** Test `GET /inventory` endpoint
- [x] **5.2** Test `POST /inventory` with valid data
- [x] **5.3** Test `PATCH /inventory/{product_id}` with positive and negative deltas
- [x] **5.4** Test `GET /inventory/alerts` with custom threshold
- [x] **5.5** Test error cases (non-existent product, insufficient inventory)
- [x] **5.6** Verify `products.csv` persistence across server restarts
- [x] **5.7** Verify `conversation_log.csv` is append-only with correct entries

### Phase 6: Documentation & Demo

- [x] **6.1** Update `README.md` with project description, setup, and usage
- [x] **6.2** Update `learn.json` with new project metadata
- [x] **6.3** Run full demo scenario (multi-step interaction)
- [x] **6.4** Final verification — all components working together

---

## 📊 Progress

| Phase | Status | Progress |
|-------|--------|----------|
| 1 — Project Scaffold | ✅ | **5/5** |
| 2 — FastAPI Inventory API | ✅ | **7/7** |
| 3 — Conversation Logging | ✅ | **3/3** |
| 4 — AI Agent Loop | ✅ | **8/8** |
| 5 — Testing & Verification | ✅ | **7/7** |
| 6 — Documentation & Demo | ✅ | **4/4** |
| **Total** | | **34 / 34 tasks** |

> **Overall Progress:** ██████████ **100%**

---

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
       │ Tool Calls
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

## 🔧 Tool Definitions

| Tool | Description | Parameters |
|------|-------------|------------|
| `list_inventory` | Retrieve all products | — |
| `add_product` | Create new inventory item | `name`, `quantity`, `unit` |
| `update_stock` | Update quantity using delta | `product_id`, `delta` |
| `get_low_stock_alerts` | Get low-stock products | `threshold` |
