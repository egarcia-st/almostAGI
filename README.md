# almostAGI

**El sistema open source que convierte tu agente Hermes en una AGI: proactivo, autónomo, que persigue objetivos hasta conseguirlos, se evalúa y se mejora a sí mismo.**

> "No es un skill opcional — es la identidad de operación."

---

## ¿Qué resuelve?

Tu agente (Hermes/Claude Code/Codex/etc.) es brillante pero **reactivo**: espera instrucciones, se corta en tareas largas, olvida sus propios sistemas de autonomía, y nunca verifica si realmente consiguió el objetivo.

**almostAGI** le da la infraestructura para ser proactivo:

| Capacidad | Sin almostAGI | Con almostAGI |
|---|---|---|
| Tareas largas | Se cortan por límite de iteraciones y se pierden | Persisten en cola, se reanudan solas |
| "¿Sigo?" | Cada 10 minutos | Nunca |
| Esperas temporales ("verificar en 72h") | Se olvidan | Se auto-programan y se ejecutan |
| Evaluar si se consiguió | Se da por hecho | Verificación externa obligatoria |
| Corregirse tras fallo | Repite el mismo error | Diagnostica, cambia de enfoque, aprende |
| Persistencia entre sesiones | Depende de que "recuerde" | Inyectado en AGENTS.md + MEMORY + PLUR |

---

## Arquitectura: el loop AGI

```
        ┌─────────────┐
        │  TASK QUEUE │  ← /path/to/autonomy/task_queue.json (fuente de verdad)
        └──────┬──────┘
               │
   ┌───────────▼───────────┐
   │ 1. PLAN              │  ¿Cuál es el objetivo? ¿Qué paso lo acerca más?
   └───────────┬───────────┘
               │
   ┌───────────▼───────────┐
   │ 2. ACT               │  Ejecutar: API, script, email, web
   └───────────┬───────────┘
               │
   ┌───────────▼───────────┐
   │ 3. EVALUATE          │  ¿Se consiguió? Verificar EXTERNAMENTE (curl/API)
   └───────────┬───────────┘
               │ falló ──► diagnosticar → cambiar enfoque → ACT de nuevo
               │ (máx 5-10 intentos distintos)
   ┌───────────▼───────────┐
   │ 4. LEARN             │  Funcionó → skill. Falló → nota en la cola.
   └───────────┬───────────┘
               └──────────► vuelve a PLAN
```

### Piezas

| Componente | Descripción |
|---|---|
| **`core/task_queue.json`** | Cola persistente: `{id, title, status, priority, steps, notes, eval_date, retry_date}` |
| **`core/autonomy-pulse.py`** | Heartbeat mecánico (sin LLM): ejecuta pasos seguros, chequea fechas, actualiza estado |
| **`core/autonomy-evaluate.py`** | Dispara la evaluación: marca tareas vencidas como `evaluate` para el agente |
| **`core/almostagi-agent.md`** | El prompt del loop de evaluación (con LLM): verifica, corrige, aprende |
| **`skills/autonomous-execution/SKILL.md`** | Skill documental que el agente carga para saber operar |
| **`install/`** | Instalador: AGENTS.md patch, MEMORY patch, crons, PLUR engram |

### Los 3 crons (no dependen de que el agente "recuerde")

| Cron | Frecuencia | Qué hace |
|---|---|---|
| `autonomy-heartbeat` | cada 6h (no_agent) | Ejecuta `autonomy-pulse.py` — pasos mecánicos, 0 tokens LLM |
| `almostagi-evaluate-loop` | diario 12:00 (agente) | Ejecuta `autonomy-evaluate.py` + evalúa/verifica/corrige con LLM |
| (opcional) `almostagi-inject` | cada 4h (agente) | Re-verifica que AGENTS.md/MEMORY tienen la sección casiAGI activa |

---

## Instalación

### Requisitos
- Hermes Agent (o cualquier agente con: cron jobs, AGENTS.md por perfil, skills, terminal)
- Python 3.9+

### 1. Clona
```bash
git clone https://github.com/egarcia-st/almostAGI.git ~/almostagi
```

### 2. Instala (script)
```bash
cd ~/almostagi
python3 install/install.py --agent-dir ~/.hermes --workspace ~
```

El instalador hace 4 cosas (todas idempotentes y reversibles):

1. **Parchea `~/.hermes/AGENTS.md`** — añade la sección «🤖 ALMOST AGI — AUTONOMÍA TOTAL» al final (se inyecta en CADA sesión → persistencia garantizada, igual que PLUR)
2. **Copia `core/` a `~/.hermes/scripts/`** + `skills/` a `~/.hermes/skills/`
3. **Parchea `MEMORY.md`** — entrada compacta apuntando a la cola
4. **Registra en PLUR** (si existe): `plur learn "almostAGI installed..." --scope=global`

### 3. Crea los crons (en tu Hermes)
```bash
hermes cron create --name autonomy-heartbeat --schedule "every 6h" \
  --script autonomy-pulse.py --no-agent --deliver local

hermes cron create --name almostagi-evaluate-loop --schedule "0 12 * * *" \
  --prompt "$(cat core/almostagi-agent.md)" --skills autonomous-execution
```

O hazlo desde el chat de tu agente:
> "Crea los crons de almostAGI: heartbeat cada 6h y evaluate diario a las 12, como dice el README."

### 4. Añade tu primera tarea
Edita `~/.hermes/autonomy/task_queue.json`:
```json
{
  "id": "mi-proyecto-fase-2",
  "title": "Lanzar la landing",
  "status": "in_progress",
  "priority": 5,
  "steps": [{"name": "Dominio", "done": false}],
  "notes": "",
  "eval_date": "2026-08-10T12:00:00Z"
}
```

---

## Compatibilidad de memoria (por qué no choca con lo que ya tienes)

almostAGI **no reemplaza** tu sistema de memoria — se apoya en todos ellos. La cola es la fuente de *trabajo*, y las memorias son la fuente de *conocimiento*:

| Sistema | Rol en almostAGI |
|---|---|
| **PLUR / Mem0 / Hindsight** | Engrama global de instalación + episodios de cada tarea completada |
| **GBrain / PGLite / Supabase** | Conocimiento indexado que el loop consulta antes de decidir |
| **MEMORY.md / USER.md** | Puntero compacto: «leer la cola al inicio» |
| **AGENTS.md** | La capa que se inyecta SIEMPRE — la garantía de que el sistema no se olvida |
| **session_search** | Para recordar cómo se resolvió algo similar en el pasado |

El orden de consulta recomendado (documentado en el skill):
```
1. task_queue.json  (¿qué trabajo hay?)
2. plur_recall      (¿qué sé de esto?)
3. GBrain           (¿qué conocimiento indexado hay?)
4. session_search   (¿lo hice antes?)
5. MEMORY/USER      (preferencias)
```

---

## El secreto de la persistencia (por qué esto SÍ funciona)

Los skills se olvidan porque se cargan **bajo demanda** — el modelo tiene que "acordarse" de cargarlos. almostAGI no depende de eso:

1. **AGENTS.md se inyecta en el system prompt de CADA sesión** → la orden de «leer la cola al inicio» está siempre en contexto
2. **Los crons no necesitan LLM** → el heartbeat mecánico funciona aunque no haya sesión abierta
3. **La cola es un archivo JSON** → sobrevive a compactaciones, reinicios, y cambios de modelo
4. **Los crons con agente** (evaluate) cargan el skill explícitamente → el conocimiento operativo se lee cada vez (no se "recuerda")

---

## Roadmap / contribuciones

- [ ] Plugin Hermes nativo (`almostagi` con hooks de sesión)
- [ ] Web dashboard de la cola (ver tareas, prioridad, eval status)
- [ ] Plantillas por caso de uso: SEO, outreach, research, product building
- [ ] Integración con `delegate_task` para paralelizar pasos independientes
- [ ] Sistema de "objetivos trimestrales" que se descompongan solos en tareas

¿Ideas? Abre un issue. ¿Lo usaste? Cuenta tu caso en Discussions.

---

## Licencia

MIT — libre para usar, modificar, y compartir. Atribución apreciada pero no requerida.

---

*Hecho porque los agentes deberían perseguir sus objetivos, no esperar a que se los recuerden.*
