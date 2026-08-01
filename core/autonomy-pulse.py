#!/usr/bin/env python3
"""autonomy-pulse.py — Corazón del sistema de autonomía.
Lee la cola de tareas persistente (/root/.hermes/autonomy/task_queue.json),
evalúa qué tareas pueden avanzar sin input humano, y ejecuta los pasos mecánicos.
Salida: reporte de estado + acciones ejecutadas (para que el cron lo entregue).
"""
import json, os, subprocess, sys, datetime, urllib.request

QUEUE = "/root/.hermes/autonomy/task_queue.json"
AUTH = "/root/.hermes/auth/google_oauth.json"
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

def load_queue():
    with open(QUEUE) as f:
        return json.load(f)

def save_queue(q):
    with open(QUEUE, "w") as f:
        json.dump(q, f, indent=2)

def run(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout[-500:] + p.stderr[-200:]
    except Exception as e:
        return -1, str(e)

def main():
    q = load_queue()
    report = []
    changed = False

    for t in q["tasks"]:
        if t["status"] != "pending":
            continue

        # --- gsc-auto-submit: test the refresh token still works, integrate script ---
        if t["id"] == "gsc-auto-submit":
            # Step 1 done: script created
            if not t["steps"][0]["done"]:
                if os.path.exists("/root/.hermes/scripts/gsc-submit-sitemap.py"):
                    t["steps"][0]["done"] = True
                    report.append("✅ gsc-auto-submit: script creado")
                    changed = True
            # Try submitting with the current access token
            if t["steps"][0]["done"] and not t["steps"][2]["done"]:
                rc, out = run("python3 /root/.hermes/scripts/gsc-submit-sitemap.py")
                if rc == 0 and "HTTP 200" in out or "HTTP 204" in out:
                    t["steps"][2]["done"] = True
                    t["status"] = "done"
                    t["updated"] = NOW
                    report.append(f"✅ gsc-auto-submit: re-submit verificado → {out.strip()[:120]}")
                    changed = True
                elif "401" in out or "expirado" in out:
                    # Token expirado → avisar que hay que re-ejecutar flujo OAuth
                    t["status"] = "blocked"
                    t["notes"] = "Access token expirado. Re-ejecutar gsc_oneshot_submit.py para renovar."
                    report.append("⛔ gsc-auto-submit: token expirado → requiere re-OAuth")
                    changed = True
                else:
                    report.append(f"⏳ gsc-auto-submit: re-submit falló: {out[:80]}")
            continue

        # --- google-index-check: wait until 48h after submit (2026-08-04) ---
        if t["id"] == "google-index-check":
            report.append("⏳ google-index-check: esperando hasta 2026-08-04 (48h post-submit)")
            continue

        # --- bing-indexnow: wait until 72h (2026-08-04) ---
        if t["id"] == "bing-indexnow":
            report.append("⏳ bing-indexnow: esperando hasta 2026-08-04 (72h)")
            continue

        # --- outreach-followups: check date ---
        if t["id"] == "outreach-followups":
            report.append("⏳ outreach-followups: follow-up programado 2026-08-06 (5 días)")
            continue

        # --- quora-signup: retry with Camofox when stable ---
        if t["id"] == "quora-signup":
            try:
                with urllib.request.urlopen("http://localhost:9377/", timeout=5) as r:
                    d = json.load(r)
                if d.get("running"):
                    report.append("⏳ quora-signup: Camofox estable — reintentar manualmente en sesión")
                else:
                    report.append("⏳ quora-signup: Camofox no running")
            except Exception:
                report.append("⏳ quora-signup: Camofox no disponible")
            continue

    if changed:
        save_queue(q)

    # Summary line
    done = sum(1 for t in q["tasks"] if t["status"] == "done")
    pending = sum(1 for t in q["tasks"] if t["status"] in ("pending", "in_progress"))
    blocked = sum(1 for t in q["tasks"] if t["status"] == "blocked")
    print(f"🤖 autonomy-pulse {NOW}")
    print(f"Cola: {done} done · {pending} en curso · {blocked} bloqueadas")
    if report:
        print("\n".join(report))
    else:
        print("Sin acciones mecánicas pendientes ahora. Tareas con espera temporal activa.")

if __name__ == "__main__":
    main()
