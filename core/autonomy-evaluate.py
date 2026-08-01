#!/usr/bin/env python3
"""almostAGI core — the self-improvement loop evaluator.
Runs at each heartbeat: for each in_progress task, checks if it has an eval_date
that has passed, then emits a prompt for the agent to evaluate (objective met? verify
externally) and to correct course if not.

This is the EVALUATE + LEARN stage of the plan→act→evaluate→learn loop.
"""
import json, datetime, os, sys

QUEUE = "/root/.hermes/autonomy/task_queue.json"
NOW = datetime.datetime.now(datetime.timezone.utc)

def load_queue():
    with open(QUEUE) as f:
        return json.load(f)

def save_queue(q):
    with open(QUEUE, "w") as f:
        json.dump(q, f, indent=2)

def main():
    q = load_queue()
    due = []
    changed = False

    for t in q["tasks"]:
        # Tasks waiting for an evaluation date
        eval_date = t.get("eval_date")
        if eval_date and t["status"] in ("in_progress", "pending", "blocked"):
            ed = datetime.datetime.fromisoformat(eval_date.replace("Z", "+00:00"))
            if NOW >= ed:
                due.append(t)
                t["status"] = "evaluate"
                t["updated"] = NOW.isoformat()
                changed = True

        # Blocked tasks with retry dates
        retry = t.get("retry_date")
        if retry and t["status"] == "blocked":
            rd = datetime.datetime.fromisoformat(retry.replace("Z", "+00:00"))
            if NOW >= rd:
                t["status"] = "in_progress"
                t.pop("retry_date", None)
                t["updated"] = NOW.isoformat()
                report.append(f"🔄 Reintentando tarea bloqueada: {t['id']}")
                changed = True

    if changed:
        save_queue(q)

    if due:
        print("🔔 TAREAS PARA EVALUAR (requieren agente):")
        for t in due:
            print(f"  - {t['id']}: {t['title']}")
            print(f"    Verifica externamente si el objetivo se cumplió. Si no → corrige y reintenta.")
            print(f"    Notas: {t.get('notes', '')[:200]}")
    else:
        print("Sin evaluaciones pendientes. Loop plan→act→evaluate→learn en espera.")

if __name__ == "__main__":
    main()
