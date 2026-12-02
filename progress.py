#!/usr/bin/env python3
"""
Progress Tracker — Interactive checklist updater.

Usage:
    uv run progress.py                    # Interactive mode (toggle items)
    uv run progress.py --status           # Show current progress only
    uv run progress.py --check <id>       # Mark a specific task as done
    uv run progress.py --uncheck <id>     # Mark a specific task as undone
    uv run progress.py --reset            # Reset all tasks to incomplete

The script parses progress.md, lets you mark tasks as done/undone,
and updates both the checkboxes and the progress table automatically.
"""

import argparse
import re
import sys
from pathlib import Path


PROGRESS_FILE = Path(__file__).resolve().parent / "progress.md"


def read_progress() -> list[str]:
    """Read progress.md and return its lines."""
    if not PROGRESS_FILE.exists():
        print(f"❌ {PROGRESS_FILE} not found. Run this script from the project root.")
        sys.exit(1)
    return PROGRESS_FILE.read_text(encoding="utf-8").splitlines(keepends=True)


def write_progress(lines: list[str]) -> None:
    """Write lines back to progress.md."""
    PROGRESS_FILE.write_text("".join(lines), encoding="utf-8")


def find_tasks(lines: list[str]) -> list[dict]:
    """
    Parse all checklist items from the lines.
    Returns a list of dicts: {id, line_index, checked, label}
    """
    tasks = []
    task_counter = 0
    for i, line in enumerate(lines):
        match = re.match(r"^\s*-\s*\[\s*([ xX])\s*\]\s*\*\*(.+?)\*\*\s*—\s*(.+)", line)
        if not match:
            match = re.match(r"^\s*-\s*\[\s*([ xX])\s*\]\s*\*\*(.+?)\*\*\s*(.+)", line)
        if not match:
            match = re.match(r"^\s*-\s*\[\s*([ xX])\s*\]\s*(.+)", line)
        if match:
            task_counter += 1
            checked = match.group(1).lower() == "x"
            # Extract full text after the checkbox marker
            full_text = line[match.end(1) + 2 :].strip()
            if full_text.startswith("]"):
                full_text = full_text[1:].strip()
            tasks.append({
                "id": task_counter,
                "line_index": i,
                "checked": checked,
                "label": full_text,
            })
    return tasks


def update_checkbox(lines: list[str], line_index: int, checked: bool) -> None:
    """Toggle a checkbox at the given line index."""
    line = lines[line_index]
    if checked:
        line = line.replace("[ ]", "[x]", 1)
        line = line.replace("[X]", "[x]", 1)
    else:
        line = line.replace("[x]", "[ ]", 1)
        line = line.replace("[X]", "[ ]", 1)
    lines[line_index] = line


def recalculate_progress(lines: list[str], tasks: list[dict]) -> None:
    """
    Recalculate the progress table at the bottom of progress.md.
    """
    total = len(tasks)
    done = sum(1 for t in tasks if t["checked"])

    # Count per phase — task labels may have bold markers like **1.1** or plain "1.1"
    phases: dict[str, dict] = {}
    phase_order: list[str] = []
    for t in tasks:
        # Match "X.Y" at the start, possibly wrapped in ** **
        phase_match = re.match(r"\*{0,2}(\d+\.\d+)\*{0,2}\s+", t["label"])
        if phase_match:
            task_num = phase_match.group(1)
            phase_key = task_num.split(".")[0]
            if phase_key not in phases:
                phases[phase_key] = {"done": 0, "total": 0}
                phase_order.append(phase_key)
            phases[phase_key]["total"] += 1
            if t["checked"]:
                phases[phase_key]["done"] += 1

    # Update the progress table rows and summary line
    phase_names = {
        "1": "Project Scaffold",
        "2": "FastAPI Inventory API",
        "3": "Conversation Logging",
        "4": "AI Agent Loop",
        "5": "Testing & Verification",
        "6": "Documentation & Demo",
    }

    new_lines = []
    in_table = False
    table_done = False
    for line in lines:
        # Detect table rows
        table_row_match = re.match(r"^\|\s*(\d)\s*[—–-]+\s*.+?\|\s*(.+?)\s*\|\s*\*\*(\d+)/(\d+)\s*\*\*\s*\|", line)

        if table_row_match:
            in_table = True
            phase_key = table_row_match.group(1)

            if phase_key in phases:
                pdone = phases[phase_key]["done"]
                ptotal = phases[phase_key]["total"]
                icon = "✅" if pdone == ptotal and ptotal > 0 else "🔄" if pdone > 0 else "🔲"
                indent = line[: line.find("|")]
                new_lines.append(f"{indent}| {phase_key} — {phase_names.get(phase_key, '')} | {icon} | **{pdone}/{ptotal}** |\n")
            else:
                new_lines.append(line)
            continue

        # Detect the total row
        total_row_match = re.match(r"^\|\s*\*\*Total\*\*\s*\|\s*\|", line)
        if total_row_match:
            in_table = True
            pct = int((done / total) * 100) if total > 0 else 0
            new_lines.append(f"| **Total** | | **{done} / {total} tasks** |\n")
            continue

        # Detect the "Overall Progress" bar line
        if in_table and not table_done:
            # Check if we've passed the table (next non-empty, non-separator line that isn't a table row)
            stripped = line.strip()
            if stripped.startswith(">"):
                # This is the progress bar line — recalculate it
                pct = int((done / total) * 100) if total > 0 else 0
                filled = pct // 10
                bar = "█" * filled + "░" * (10 - filled)
                new_lines.append(f"> **Overall Progress:** {bar} **{pct}%**\n")
                table_done = True
                continue
            elif stripped.startswith("|") and ("---" in stripped or "===" in stripped):
                new_lines.append(line)
                continue
            elif stripped == "" or stripped.startswith("|"):
                new_lines.append(line)
                continue
            else:
                # We've left the table but haven't hit the progress bar yet
                # Just pass through
                pass

        # If we were in the table and now hit an empty line or non-table content
        if in_table and not table_done:
            stripped = line.strip()
            if stripped.startswith(">"):
                pct = int((done / total) * 100) if total > 0 else 0
                filled = pct // 10
                bar = "█" * filled + "░" * (10 - filled)
                new_lines.append(f"> **Overall Progress:** {bar} **{pct}%**\n")
                table_done = True
                continue

        new_lines.append(line)

    # If we never found/replaced the progress bar, append one
    if not table_done:
        pct = int((done / total) * 100) if total > 0 else 0
        filled = pct // 10
        bar = "█" * filled + "░" * (10 - filled)
        new_lines.append(f"> **Overall Progress:** {bar} **{pct}%**\n")

    lines[:] = new_lines


def show_status() -> None:
    """Display current progress without interactive prompts."""
    lines = read_progress()
    tasks = find_tasks(lines)
    total = len(tasks)
    done = sum(1 for t in tasks if t["checked"])
    pct = int((done / total) * 100) if total > 0 else 0
    filled = pct // 10
    bar = "█" * filled + "░" * (10 - filled)

    print(f"\n📊 **Progress: {done}/{total} tasks completed ({pct}%)**")
    print(f"   {bar}\n")

    for t in tasks:
        status_icon = "✅" if t["checked"] else "⬜"
        print(f"  {status_icon}  [{t['id']:2d}] {t['label']}")

    print()


def interactive_toggle() -> None:
    """Interactive mode: show tasks and let user toggle them."""
    lines = read_progress()
    tasks = find_tasks(lines)

    while True:
        total = len(tasks)
        done = sum(1 for t in tasks if t["checked"])
        pct = int((done / total) * 100) if total > 0 else 0
        filled = pct // 10
        bar = "█" * filled + "░" * (10 - filled)

        print("\n" + "=" * 60)
        print(f"  📋 PROGRESS: {done}/{total} tasks  |  {bar}  {pct}%")
        print("=" * 60)

        for t in tasks:
            status_icon = "✅" if t["checked"] else "⬜"
            print(f"  {status_icon}  [{t['id']:2d}] {t['label']}")

        print("\n  Commands:")
        print("    <number>   — Toggle task on/off")
        print("    a          — Mark all done")
        print("    n          — Mark all undone")
        print("    q          — Save & quit")
        print("    x          — Quit without saving")
        print()

        choice = input("  ❯ ").strip().lower()

        if choice == "q":
            # Recalculate table and save
            recalculate_progress(lines, tasks)
            write_progress(lines)
            show_status()
            print("✅ Progress saved to progress.md")
            return
        elif choice == "x":
            print("🚫 Exited without saving.")
            return
        elif choice == "a":
            for t in tasks:
                t["checked"] = True
                update_checkbox(lines, t["line_index"], True)
        elif choice == "n":
            for t in tasks:
                t["checked"] = False
                update_checkbox(lines, t["line_index"], False)
        else:
            try:
                task_id = int(choice)
                task = next((t for t in tasks if t["id"] == task_id), None)
                if task:
                    task["checked"] = not task["checked"]
                    update_checkbox(lines, task["line_index"], task["checked"])
                else:
                    print(f"  ❌ No task with id {task_id}")
            except ValueError:
                print("  ❌ Invalid input. Enter a number, 'a', 'n', 'q', or 'x'.")


def main():
    parser = argparse.ArgumentParser(
        description="Interactive progress tracker for progress.md"
    )
    parser.add_argument("--status", action="store_true", help="Show current progress")
    parser.add_argument("--check", type=int, nargs="+", metavar="ID", help="Mark one or more tasks as completed")
    parser.add_argument("--uncheck", type=int, nargs="+", metavar="ID", help="Mark one or more tasks as not completed")
    parser.add_argument("--reset", action="store_true", help="Reset all tasks")
    args = parser.parse_args()

    if args.status:
        show_status()
        return

    if args.reset:
        lines = read_progress()
        tasks = find_tasks(lines)
        for t in tasks:
            t["checked"] = False
            update_checkbox(lines, t["line_index"], False)
        recalculate_progress(lines, tasks)
        write_progress(lines)
        print("🔄 All tasks have been reset.")
        show_status()
        return

    if args.check is not None:
        lines = read_progress()
        tasks = find_tasks(lines)
        for check_id in args.check:
            task = next((t for t in tasks if t["id"] == check_id), None)
            if task:
                task["checked"] = True
                update_checkbox(lines, task["line_index"], True)
                print(f"✅ Task [{check_id:2d}] marked as completed.")
            else:
                print(f"❌ No task with id {check_id}")
        recalculate_progress(lines, tasks)
        write_progress(lines)
        show_status()
        return

    if args.uncheck is not None:
        lines = read_progress()
        tasks = find_tasks(lines)
        for uncheck_id in args.uncheck:
            task = next((t for t in tasks if t["id"] == uncheck_id), None)
            if task:
                task["checked"] = False
                update_checkbox(lines, task["line_index"], False)
                print(f"↩️  Task [{uncheck_id:2d}] marked as not completed.")
            else:
                print(f"❌ No task with id {uncheck_id}")
        recalculate_progress(lines, tasks)
        write_progress(lines)
        show_status()
        return

    # Default: interactive mode
    interactive_toggle()


if __name__ == "__main__":
    main()