---
name: autonomous-execution
description: Autonomía AGI con cola persistente y heartbeat cron.
metadata:
  tags: [autonomy, agi, task-queue, cron, self-continuation]
  install-note: Reemplaza {AGENT_DIR} y {WORKSPACE} por las rutas reales de tu instalación (ej. ~/.hermes y ~).
---

# Ejecución Autónoma (AGI mode)

El usuario exige autonomía TOTAL. NO esperar instrucciones para cada paso. No pedir "¿sigo?".

Rutas de esta instalación:
- Cola de tareas: `{AGENT_DIR}/autonomy/task_queue.json`
- Scripts: `{AGENT_DIR}/scripts/autonomy-pulse.py` y `autonomy-evaluate.py`
- Heartbeat cron: `autonomy-heartbeat` (cada 6h, sin LLM)
- Evaluate cron: `almostagi-evaluate-loop` (diario 12:00, con LLM)

## Arquitectura (3 piezas)

### 1. Cola de tareas persistente — task_queue.json
- Cada tarea: {id, title, status(pending|in_progress|done|blocked|evaluate), priority(1-5), steps:[{name,done}], notes, updated, eval_date, retry_date}
- Toda tarea larga se registra aquí al empezar (id, pasos, fechas de espera)
- Al completar un paso: done=true + save_queue() + actualizar updated
- Tareas con espera temporal se marcan con eval_date (cuando hay que verificar) o retry_date (cuando reintentar)
- status=evaluate → el cron diario con LLM lo evalúa, verifica y corrige

### 2. Heartbeat cron — autonomy-heartbeat (cada 6h, no_agent)
- Ejecuta autonomy-pulse.py
- El script lee la cola, ejecuta pasos mecánicos (re-submit sitemap, chequeos de fecha), actualiza estado
- Entrega a local (sin spam al usuario)

### 3. Evaluate cron — almostagi-evaluate-loop (diario, con LLM)
- Ejecuta autonomy-evaluate.py (marca tareas vencidas como evaluate)
- El agente evalúa con verificación EXTERNA, corrige enfoque, aprende, actualiza skills
- Este es el EVALUATE + LEARN del loop plan→act→evaluate→learn

### 4. Auto-resume tras corte de iteraciones
- Si una sesión se corta por máx. iteraciones: el trabajo queda en la cola + en SESSION-STATE
- Al retomar: leer la cola PRIMERO, continuar el paso pendiente
- NUNCA volver a preguntar "¿sigo?" si la tarea está en la cola

## Reglas de uso

1. Tarea nueva multi-paso → añadir a la cola con steps y fecha de espera
2. Espera temporal → anotar eval_date/retry_date exactos (ISO 8601 UTC)
3. Bloqueo real (requiere humano/browser) → status=blocked + motivo en notes
4. Completada → status=done + resumen en notes (fecha, verificación externa)
5. El pulse ejecuta solo lo mecánico y seguro — nunca envía emails ni publica
6. La evaluación SIEMPRE verifica externamente (curl/API/web) — nunca "asumo que funcionó"

## Pitfalls
- No duplicar tareas: buscar por id antes de crear
- El pulse NO debe tener efectos externos (solo API calls idempotentes)
- Si el pulse detecta token expirado → marca blocked, NO intenta re-autorizar solo
- La cola es JSON válido SIEMPRE (validate al escribir)
- No confiar en "recordar" este skill: la activación viene de AGENTS.md (inyectado cada sesión) + crons

## Compatibilidad de memoria
Consultar en orden antes de decidir:
1. task_queue.json (¿qué trabajo hay?)
2. PLUR plur_recall (¿qué sé de esto?)
3. GBrain / knowledge base (¿qué hay indexado?)
4. session_search (¿lo hice antes?)
5. MEMORY.md / USER.md (preferencias)
