# almostAGI — Architecture

## El problema

Los agentes LLM (Hermes, Claude Code, Codex) son reactivos por defecto:
- Esperan una instrucción para cada acción
- Se cortan en tareas largas (límite de iteraciones, compactación de contexto)
- "Olvidan" sus propios sistemas porque los skills se cargan bajo demanda
- Reportan "hecho" sin verificar (o peor, fabrican resultados)
- No tienen noción de objetivo → no evalúan si lo consiguieron

almostAGI añade **identidad de operación** + **infraestructura**: el agente deja de ser
reactivo y pasa a perseguir objetivos con un loop plan→act→evaluate→learn.

## Principios de diseño

1. **No confiar en el "recuerdo"** — todo lo importante es un archivo o un cron, no una skill que el modelo debe acordarse de cargar
2. **Fuente de verdad única** — la task queue (JSON) es el estado del trabajo; las memorias (PLUR, GBrain, MEMORY.md) son el conocimiento
3. **Mecánico sin LLM** — el heartbeat corre sin modelo (0 tokens); el LLM solo se usa donde hace falta (evaluar, decidir)
4. **Verificación externa obligatoria** — "completado" requiere evidencia (curl, API, extracción)
5. **Idempotente y reversible** — el instalador puede ejecutarse N veces y desinstalarse

## El loop AGI

```
              ┌──────────────────┐
              │   TASK QUEUE     │  JSON persistente (estado)
              └────────┬─────────┘
                       │
        ┌──────────────▼──────────────┐
        │ PLAN                        │
        │ · leer cola + memorias      │
        │ · elegir paso de max impacto│
        └──────────────┬──────────────┘
                       │
        ┌──────────────▼──────────────┐
        │ ACT                         │
        │ · API / script / email / web│
        │ · tool más fiable primero   │
        └──────────────┬──────────────┘
                       │
        ┌──────────────▼──────────────┐
        │ EVALUATE                    │
        │ · verificación EXTERNA      │
        │ · ¿objetivo cumplido?       │
        └──┬──────────────┬───────────┘
        no │              │ sí
        ┌──▼──────────┐ ┌─▼─────────────┐
        │ diagnosticar│ │ LEARN         │
        │ cambiar     │ │ · skill si    │
        │ enfoque     │ │   funciona    │
        │ (max 5-10)  │ │ · nota si no  │
        └──┬──────────┘ └─┬─────────────┘
           └──────────────┼──────────────┘
                          │
              vuelve a PLAN (nuevo objetivo o mismo)
```

## Capas de persistencia (por qué no se olvida)

| # | Capa | Mecanismo | Por qué persiste |
|---|---|---|---|
| 1 | **AGENTS.md** | Se inyecta en el system prompt de CADA sesión | El modelo no decide cargarlo — el runtime lo inyecta |
| 2 | **Cron heartbeat** | Corre sin LLM cada 6h | Funciona sin sesión abierta, sin tokens |
| 3 | **Cron evaluate** | Corre con LLM diario | Carga el skill explícitamente (lectura forzada) |
| 4 | **MEMORY.md** | Puntero compacto | Se inyecta en cada turno (aunque sea corto) |
| 5 | **PLUR engram** | Memoria episódica | `plur_recall` lo encuentra en búsquedas de contexto |
| 6 | **Task queue JSON** | Archivo plano | Sobrevive compactaciones, reinicios, cambio de modelo |

## Componentes

### `core/autonomy-pulse.py`
Heartbeat mecánico. Lee la cola, ejecuta pasos seguros e idempotentes
(re-submit de sitemaps, chequeos de fecha, reintentos programados).
No usa LLM. Corre vía cron `no_agent`.

### `core/autonomy-evaluate.py`
Marca tareas con `eval_date` vencida como `status=evaluate` y tareas bloqueadas
con `retry_date` vencida como `in_progress`. No decide — prepara la decisión.

### `core/almostagi-agent.md`
El prompt del cron evaluate (con LLM). Instrucciones: verificar externamente,
marcar done con evidencia, corregir enfoque si falló, aprender en skills.

### `skills/autonomous-execution/SKILL.md`
Documentación operativa que el agente carga al recibir el cron evaluate.
Rutas con placeholders `{AGENT_DIR}` para portabilidad.

### `install/install.py`
Instala las 6 capas. Idempotente (skip si ya está) y reversible (--uninstall).

## Compatibilidad con memorias existentes

almostAGI no reemplaza ningún sistema de memoria — los integra:

- **PLUR**: guarda un engrama global de instalación y captura episodios de cada tarea
  completada (`plur capture`). El loop consulta `plur_recall` antes de decidir.
- **GBrain**: el loop consulta el conocimiento indexado (MCP) para no re-inventar.
- **MEMORY.md**: solo un puntero (la cola es la fuente de verdad de TRABAJO; MEMORY es de HECHOS).
- **session_search**: para recordar resoluciones pasadas de problemas similares.

Orden de consulta: task_queue → PLUR → GBrain → session_search → MEMORY/USER.

## Seguridad

- El heartbeat (sin LLM) NUNCA envía emails, publica, ni ejecuta acciones con efectos
  externos no idempotentes.
- El evaluate (con LLM) sigue las reglas del perfil: VBR, no fabricar, bloqueos honestos.
- El instalador solo toca AGENTS.md, MEMORY.md, scripts/, skills/ — nunca datos del usuario.
- Todo reversible con --uninstall.

## Testing

- `install/install.py --agent-dir /tmp/test-hermes` → verificar archivos creados
- Ejecutar 2ª vez → verificar "skip" (idempotencia)
- `--uninstall` → verificar limpieza
- `python3 core/autonomy-pulse.py` → debe imprimir estado de la cola sin error
- `python3 core/autonomy-evaluate.py` → debe listar tareas vencidas o decir "sin evaluaciones"
