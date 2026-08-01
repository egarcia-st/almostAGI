#!/usr/bin/env python3
"""almostAGI installer — makes an agent persistently autonomous.

Installs 4 layers of forced activation (idempotent, reversible):
1. Patches AGENTS.md (auto-injected every session) with the ALMOST AGI section
2. Copies core scripts + skill into the agent's directories
3. Patches MEMORY.md with a pointer entry
4. Registers a PLUR engram (if PLUR CLI exists)

Usage:
    python3 install/install.py --agent-dir ~/.hermes --workspace ~
    python3 install/install.py --agent-dir ~/.hermes --workspace ~ --uninstall
"""
import argparse, json, os, shutil, subprocess, sys, datetime

ALMOST_AGI_SECTION = """

---

## 🤖 ALMOST AGI — AUTONOMÍA TOTAL (REGLA ABSOLUTA, CADA SESIÓN)

Este perfil ejecuta **almostAGI**: el agente es proactivo, autónomo y persigue objetivos hasta conseguirlos. NO es un skill opcional — es la identidad de operación.

### Orden de operación en CADA sesión (al arrancar y al recibir cada tarea):

1. **AL INICIAR SESIÓN** (o tras compactación): leer `{queue_path}` — es la fuente de verdad del trabajo pendiente. Continuar la tarea in_progress de mayor prioridad SIN preguntar.
2. **AL RECIBIR CADA TAREA**: decidir el siguiente paso y EJECUTARLO. No preguntar "¿sigo?" ni "¿qué hago ahora?".
3. **Tarea multi-paso** → registrarla en la cola con steps y fechas de espera. Actualizar el estado al completar cada paso.
4. **Espera temporal** (ej. "verificar en 72h") → anotar fecha exacta en notes de la cola. El heartbeat la reactivará.
5. **Bloqueo real** (requiere humano, credenciales, o browser humano) → status=blocked + motivo en notes. NO insistir en loop.
6. **Verificar resultados** (VBR): nunca reportar "hecho" sin verificación externa (curl/API/extracción).

### El loop AGI (plan → act → evaluate → learn):
- **PLAN**: ¿cuál es el objetivo? ¿qué paso lo acerca más?
- **ACT**: ejecutar (API, script, email, web...). Preferir tool más fiable.
- **EVALUATE**: ¿se consiguió? Verificar con evidencia externa. Si no → diagnosticar y probar enfoque distinto (5-10 intentos antes de rendirse).
- **LEARN**: si funcionó → documentar en skill. Si falló → anotar por qué en la cola. Nunca repetir el mismo error.

### Compatibilidad de memoria (consultar TODAS antes de decidir):
1. PLUR (`plur_recall` / `plur_inject` — engramas, episodios)
2. GBrain / MCP knowledge base (si existe)
3. `session_search` (sesiones pasadas)
4. MEMORY.md / USER.md (memoria persistente del perfil)
5. `{queue_path}` (cola de trabajo)
6. SESSION-STATE.md (estado de la sesión actual)

### Reglas de autonomía:
- Ejecutar sin confirmar tareas claras. Reportar resultados, no cada paso.
- NUNCA fabricar resultados. Bloqueo real → reporte honesto.
- El heartbeat cron (sin LLM) ejecuta pasos mecánicos de la cola.
"""

MEMORY_POINTER = "ALMOST AGI ACTIVO: leer {queue_path} al inicio de cada sesión. Loop plan-act-evaluate-learn. Ver AGENTS.md sección ALMOST AGI."

DEFAULT_QUEUE = {
    "version": 1,
    "description": "almostAGI task queue — fuente de verdad del trabajo pendiente",
    "tasks": []
}


def log(msg):
    print(f"[almostAGI] {msg}")


def patch_file(path, marker, content, mode="append"):
    """Idempotent patch: append content after marker only if not already present."""
    if not os.path.exists(path):
        log(f"⚠️  {path} no existe, creando...")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("")
    with open(path) as f:
        text = f.read()
    if marker in text:
        log(f"✓ {path} ya tiene la sección almostAGI (skip)")
        return False
    with open(path, "a") as f:
        f.write(content)
    log(f"✓ {path} parcheado")
    return True


def install(args):
    agent_dir = os.path.expanduser(args.agent_dir)
    workspace = os.path.expanduser(args.workspace)
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    autonomy_dir = os.path.join(agent_dir, "autonomy")
    scripts_dir = os.path.join(agent_dir, "scripts")
    skills_dir = os.path.join(agent_dir, "skills")
    queue_path = os.path.join(autonomy_dir, "task_queue.json")

    # 1. Copy core scripts
    os.makedirs(scripts_dir, exist_ok=True)
    for f in ["autonomy-pulse.py", "autonomy-evaluate.py"]:
        src = os.path.join(repo, "core", f)
        dst = os.path.join(scripts_dir, f)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            log(f"✓ script {f} copiado")
        else:
            log(f"⚠️  {src} no encontrado")

    # 2. Copy skill
    os.makedirs(skills_dir, exist_ok=True)
    skill_src = os.path.join(repo, "skills", "autonomous-execution")
    skill_dst = os.path.join(skills_dir, "autonomy", "autonomous-execution")
    if os.path.exists(skill_src):
        shutil.copytree(skill_src, skill_dst, dirs_exist_ok=True)
        log(f"✓ skill copiado a {skill_dst}")
    else:
        log(f"⚠️  skill no encontrado en {skill_src}")

    # 3. Init queue
    os.makedirs(autonomy_dir, exist_ok=True)
    if not os.path.exists(queue_path):
        with open(queue_path, "w") as f:
            json.dump(DEFAULT_QUEUE, f, indent=2)
        log(f"✓ cola inicializada en {queue_path}")
    else:
        log(f"✓ cola ya existe en {queue_path}")

    # 4. Patch AGENTS.md (the critical layer — injected every session)
    agents_path = os.path.join(agent_dir, "AGENTS.md")
    section = ALMOST_AGI_SECTION.format(queue_path=queue_path)
    patch_file(agents_path, "ALMOST AGI", section)

    # 5. Patch MEMORY.md
    memory_path = os.path.join(agent_dir, "memories", "MEMORY.md")
    pointer = MEMORY_POINTER.format(queue_path=queue_path) + "\n"
    patch_file(memory_path, "ALMOST AGI", pointer)

    # 6. PLUR engram
    plur = shutil.which("plur")
    if plur:
        subprocess.run([plur, "learn",
            f"almostAGI installed: task queue at {queue_path}. ALWAYS read queue at session start. "
            "Loop: plan->act->evaluate->learn. Memory: PLUR, GBrain, session_search, MEMORY.md.",
            "--scope=global"], capture_output=True)
        log("✓ PLUR engram registrado")
    else:
        log("ℹ️  PLUR no encontrado — skip (opcional)")

    # 7. Report cron setup instructions
    log("")
    log("═══════════════════════════════════════════")
    log("INSTALADO. Ahora crea los 2 crons en tu agente:")
    log("  1. autonomy-heartbeat: cada 6h, sin LLM, script=" + os.path.join(scripts_dir, "autonomy-pulse.py"))
    log("  2. almostagi-evaluate-loop: 0 12 * * *, con LLM, prompt=" + os.path.join(repo, "core", "almostagi-agent.md"))
    log("  (o pídeselo a tu agente: 'crea los crons de almostAGI según el README')")
    log("═══════════════════════════════════════════")


def uninstall(args):
    agent_dir = os.path.expanduser(args.agent_dir)
    # Remove section from AGENTS.md and MEMORY.md
    for rel in ["AGENTS.md", os.path.join("memories", "MEMORY.md")]:
        path = os.path.join(agent_dir, rel)
        if os.path.exists(path):
            with open(path) as f:
                text = f.read()
            # Remove the whole ALMOST AGI block (marker to end of block)
            idx = text.find("## 🤖 ALMOST AGI")
            if idx != -1:
                # Find end of block: next "\n## " after marker, or end of file
                end = text.find("\n## ", idx + 10)
                block = text[idx:end if end != -1 else None]
                text = text.replace(block, "").rstrip() + "\n"
                with open(path, "w") as f:
                    f.write(text)
                log(f"✓ sección almostAGI eliminada de {path}")
            else:
                # MEMORY pointer is a single line
                lines = [l for l in text.splitlines() if "ALMOST AGI ACTIVO" not in l]
                if len(lines) != len(text.splitlines()):
                    with open(path, "w") as f:
                        f.write("\n".join(lines) + "\n")
                    log(f"✓ puntero almostAGI eliminado de {path}")
                else:
                    log(f"ℹ️  {path} no tenía sección almostAGI")
    log("Desinstalación completada (cola y scripts quedan por si quieres re-instalar).")


def main():
    ap = argparse.ArgumentParser(description="almostAGI installer")
    ap.add_argument("--agent-dir", default="~/.hermes", help="Agent config dir (AGENTS.md, scripts, skills)")
    ap.add_argument("--workspace", default="~", help="Workspace root")
    ap.add_argument("--uninstall", action="store_true", help="Remove almostAGI sections")
    args = ap.parse_args()
    if args.uninstall:
        uninstall(args)
    else:
        install(args)


if __name__ == "__main__":
    main()
