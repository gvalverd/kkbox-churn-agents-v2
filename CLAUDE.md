# CLAUDE.md: cómo trabaja el equipo en este repositorio

Este repositorio resuelve el caso KKBox con el equipo de
[agentic-dev-team](https://github.com/gvalverd/agentic-dev-team), instalado al lado en modo editable (`scripts/setup_wsl.sh`).
Las reglas son las del framework, más tres propias de datos con fechas.

## Reglas del framework

- No programes desde el chat sin una tarea: todo trabajo sale de `backlog.yaml` y tiene
  rol, rama, entregable y validación.
- Usa el subagente del rol de la tarea (`.claude/agents/`, generado con
  `python scripts/sync_adapter.py`). El modelo lo decide el
  enrutador (`agentic --config config plan backlog.yaml --why`).
- Antes de escribir código nuevo, mira si hay una plantilla o una utilidad sin IA, y
  consulta en `assets.yaml` los activos que la tarea cita en `reuse:` (código, modelos y
  papers que ya tenemos). Al terminar, deja en `project/reports/reuse.json` qué hiciste
  con cada uno, o por qué no lo usaste; `scripts/check_reuse.py --task <ID>` lo comprueba.
  Si encuentras algo reutilizable que no está en el registro, añádelo.
- Una rama por tarea; un worktree por agente cuando trabajan en paralelo.
- Commits con Conventional Commits y el ID de la tarea.
- Una tarea está terminada cuando
  `agentic --config config run backlog.yaml --mode validate --only <ID>` pasa.
  "Pendiente" (aprobación humana o juez LLM) no es "terminada".
- No edites `config/*.yaml` a mano: las tareas nuevas van en
  `config/extra/roles.kkbox.yaml` y se regeneran con `python scripts/sync_config.py`.
- Antes de la ingesta (T08, T42), T01 y T02 tienen que estar aprobadas en
  `approvals.yaml`. Si siguen pendientes, para y avisa.

## Reglas de este caso

1. **Ninguna variable usa información posterior a su corte.** Toda lectura de eventos
   pasa por una única función que filtra por fecha de corte. Si una variable necesita
   otra cosa, se discute en un ADR antes de escribirla.
2. **La etiqueta no se toca para mejorar la métrica.** Se deriva con la regla oficial de
   30 días (T10) y cualquier cambio queda en un ADR.
3. **Datos y credenciales fuera del repositorio.** Los datos de la competición no se
   redistribuyen; el token de Kaggle lo configura Gabriel en su máquina y ningún agente
   lo lee, lo escribe ni lo pide.
