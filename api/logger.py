"""
Conversation Logger — Append-only CSV logging for agent interactions.

Logs user messages, agent responses, tool calls, and tool results
to data/conversation_log.csv with columns: actor, message, tool_call, timestamp.
"""

import csv
from datetime import datetime, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_FILE = DATA_DIR / "conversation_log.csv"
FIELDS = ["actor", "message", "tool_call", "timestamp"]


def _ensure_file() -> None:
    """Create the CSV file with headers if it doesn't exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_FILE.exists():
        with LOG_FILE.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)


def log(actor: str, message: str, tool_call: str = "") -> None:
    """
    Append a single row to the conversation log.

    Args:
        actor: One of 'user', 'agent', or 'tool'.
        message: The content of the message.
        tool_call: The tool name if this entry records a tool call (optional).
    """
    _ensure_file()
    timestamp = datetime.now(timezone.utc).isoformat()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([actor, message, tool_call, timestamp])


def get_history(limit: int = 50) -> list[dict]:
    """Return the last N log entries as a list of dicts."""
    _ensure_file()
    with LOG_FILE.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return rows[-limit:]