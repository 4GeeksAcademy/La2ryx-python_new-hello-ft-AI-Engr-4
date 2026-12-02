"""
AI Agent — Inventory Management Assistant (Carla).

Implements a manual Observe → Think → Act → Update → Repeat agent loop
using OpenAI's function calling API. No agent frameworks used.
"""

import json
import os
import sys
from typing import Any

import requests
from dotenv import load_dotenv
from openai import OpenAI

from api.logger import log as log_conversation

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv(override=True)  # override=True so .env takes precedence over stale env vars

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "")  # e.g. https://openrouter.ai/api/v1
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

if not OPENAI_API_KEY:
    print("❌ OPENAI_API_KEY not set in .env file.")
    print("   Add your key: echo 'OPENAI_API_KEY=sk-...' >> .env")
    sys.exit(1)

client_kwargs = {"api_key": OPENAI_API_KEY}
if OPENAI_BASE_URL:
    client_kwargs["base_url"] = OPENAI_BASE_URL
client = OpenAI(**client_kwargs)

# ---------------------------------------------------------------------------
# Tool Definitions (OpenAI function-calling schema)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_inventory",
            "description": "Retrieve all products currently in inventory with their stock levels.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_product",
            "description": "Add a new product to the inventory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Product name, e.g. 'Oat Milk'",
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Stock quantity to add",
                    },
                    "unit": {
                        "type": "string",
                        "description": "Unit of measure, e.g. 'liters', 'kg', 'bottles'",
                    },
                },
                "required": ["name", "quantity", "unit"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_stock",
            "description": "Update the stock quantity of a product using a positive or negative delta. For example, +5 adds 5 units, -3 removes 3 units.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "ID of the product to update",
                    },
                    "delta": {
                        "type": "integer",
                        "description": "Quantity change (positive to add stock, negative to remove stock)",
                    },
                },
                "required": ["product_id", "delta"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_low_stock_alerts",
            "description": "Get a list of products whose stock is at or below a given threshold.",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {
                        "type": "integer",
                        "description": "Stock threshold — products at or below this quantity are flagged (default: 10)",
                    },
                },
                "required": [],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# API Integration Functions (HTTP calls to the FastAPI server)
# ---------------------------------------------------------------------------

def api_list_inventory() -> str:
    """GET /inventory — return all products as a JSON string."""
    try:
        resp = requests.get(f"{API_BASE_URL}/inventory", timeout=10)
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)
    except requests.RequestException as e:
        return _format_error(e)


def api_add_product(name: str, quantity: int, unit: str) -> str:
    """POST /inventory — create a new product and return it as JSON."""
    try:
        resp = requests.post(
            f"{API_BASE_URL}/inventory",
            json={"name": name, "quantity": quantity, "unit": unit},
            timeout=10,
        )
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)
    except requests.RequestException as e:
        return _format_error(e)


def api_update_stock(product_id: int, delta: int) -> str:
    """PATCH /inventory/{product_id} — update stock by delta."""
    try:
        resp = requests.patch(
            f"{API_BASE_URL}/inventory/{product_id}",
            json={"delta": delta},
            timeout=10,
        )
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)
    except requests.RequestException as e:
        return _format_error(e)


def api_get_low_stock_alerts(threshold: int = 10) -> str:
    """GET /inventory/alerts?threshold=X — get low-stock products."""
    try:
        resp = requests.get(
            f"{API_BASE_URL}/inventory/alerts",
            params={"threshold": threshold},
            timeout=10,
        )
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)
    except requests.RequestException as e:
        return _format_error(e)


def _format_error(error: requests.RequestException) -> str:
    """Format an HTTP error into a readable string."""
    if error.response is not None:
        try:
            detail = error.response.json().get("detail", error.response.text)
        except Exception:
            detail = error.response.text
        return f"Error {error.response.status_code}: {detail}"
    return f"Connection error: {error}"


# Dispatch table mapping tool names to API functions
TOOL_DISPATCH: dict[str, Any] = {
    "list_inventory": lambda args: api_list_inventory(),
    "add_product": lambda args: api_add_product(**args),
    "update_stock": lambda args: api_update_stock(**args),
    "get_low_stock_alerts": lambda args: api_get_low_stock_alerts(**args),
}


# ---------------------------------------------------------------------------
# Conversation History Management
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are Carla, a friendly and efficient AI inventory management assistant "
        "for a coffee shop supply business. You help staff manage stock levels, "
        "add new products, update quantities, and alert about low-stock items.\n\n"
        "You have access to these tools:\n"
        "- list_inventory: View all products and their stock levels.\n"
        "- add_product: Add a new product to inventory (name, quantity, unit).\n"
        "- update_stock: Update a product's stock with a positive or negative delta.\n"
        "- get_low_stock_alerts: Check which products are running low.\n\n"
        "Rules:\n"
        "1. Use the appropriate tool(s) to fulfill the user's request.\n"
        "2. When you get tool results, present them clearly and conversationally.\n"
        "3. If there's an error, explain it and suggest next steps.\n"
        "4. When the request is complete, provide a brief summary.\n"
        "5. Always be concise, helpful, and friendly.\n"
        "6. For product names, use the exact name returned by the API."
    ),
}


def build_messages(history: list[dict]) -> list[dict]:
    """Build the full message list from history, prepending the system prompt."""
    return [SYSTEM_PROMPT, *history]


# ---------------------------------------------------------------------------
# Agent Loop: Observe → Think → Act → Update → Repeat
# ---------------------------------------------------------------------------

def execute_tool(tool_name: str, arguments: dict) -> str:
    """
    Execute a tool by name with the given arguments.
    Returns the result as a formatted string.
    """
    handler = TOOL_DISPATCH.get(tool_name)
    if handler is None:
        return f"Error: unknown tool '{tool_name}'"
    try:
        return handler(arguments)
    except Exception as exc:
        return f"Error executing {tool_name}: {exc}"


def run_agent_loop(user_input: str, history: list[dict]) -> str:
    """
    Run one full agent turn using the Observe → Think → Act → Update → Repeat loop.

    1. Observe   — Append user message to history
    2. Think     — Call LLM with history + tool definitions
    3. Act       — If LLM requests a tool call, execute it
    4. Update    — Inject tool result back into context
    5. Repeat    — Go back to step 2 until LLM gives a final text response

    Returns the agent's final response text.
    """
    # --- Observe ---
    history.append({"role": "user", "content": user_input})
    log_conversation("user", user_input)

    max_iterations = 10

    for iteration in range(max_iterations):
        # --- Think ---
        messages = build_messages(history)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

        choice = response.choices[0]
        msg = choice.message

        # --- Act? (check if LLM wants to call a tool) ---
        if msg.tool_calls:
            for tool_call in msg.tool_calls:
                tool_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    arguments = {}

                # Log the tool call
                log_conversation("agent", f"Calling tool: {tool_name}", tool_name)

                # --- Act ---
                result = execute_tool(tool_name, arguments)

                # Log the tool result
                log_conversation("tool", result, tool_name)

                # --- Update ---
                # Add the assistant's tool-call message to history
                history.append({
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
                })

                # Add the tool result
                history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

            # Repeat — go back to Think
            continue
        else:
            # No tool calls → this is the final text response
            final_text = msg.content or ""
            history.append({"role": "assistant", "content": final_text})
            log_conversation("agent", final_text)
            return final_text

    # Safety valve: if we exceed max iterations
    fallback = (
        "I apologize, but I'm having trouble completing your request. "
        "Could you please rephrase or break it down into simpler steps?"
    )
    history.append({"role": "assistant", "content": fallback})
    log_conversation("agent", fallback)
    return fallback


# ---------------------------------------------------------------------------
# CLI Interface ("Carla > " prompt)
# ---------------------------------------------------------------------------

def main() -> None:
    """Carla CLI — interactive inventory assistant."""

    print()
    print("╔══════════════════════════════════════════╗")
    print("║  ☕  Carla — Coffee Shop Inventory        ║")
    print("║       AI-Powered Stock Assistant          ║")
    print("╚══════════════════════════════════════════╝")
    print()
    print("Commands:  type your request, or 'exit' to quit.")
    print()

    history: list[dict] = []  # In-memory conversation history

    # Log session start
    log_conversation("agent", "Session started — Carla ready.")

    while True:
        try:
            user_input = input("Carla > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print("👋 Goodbye! Happy to help anytime.")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print()
            print("👋 Goodbye! Happy to help anytime.")
            log_conversation("agent", "Session ended.")
            break

        # Run the agent loop
        response = run_agent_loop(user_input, history)

        # Display the final response
        print(response)
        print()


if __name__ == "__main__":
    main()