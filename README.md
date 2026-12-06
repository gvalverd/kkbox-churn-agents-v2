# kkbox-churn-agents

**Segundo caso de [agentic-dev-team](https://github.com/gvalverd/agentic-dev-team): la
misma pregunta que en Telco (a quién atender y cómo), ahora con datos que tienen fechas.**

El caso Telco era una foto fija. KKBox (WSDM Cup 2018) trae dos años largos de
transacciones de suscripción, y con ellas tres trampas que una foto fija no tiene:
etiquetas que hay que construir, variables que pueden mirar el futuro sin que nadie se
dé cuenta y validaciones que mezclan meses. Este repositorio las resuelve con el mismo
equipo de agentes, el mismo esquema de roles y validadores y un validador nuevo de fuga
temporal.

## Estado

Fase de **definición**. Pendiente de aprobación humana antes de empezar la ingesta.

| Entregable | Tarea | Estado |
|---|---|---|
| [Petición de negocio](00-brief.md) | — | Inventada para el caso, marcada como tal |
| [Documento funcional](docs/01-documento-funcional.md) | T01 | Pendiente de aprobación |
| [Historias de usuario](docs/02-historias-de-usuario.md) | T02 | Pendiente de aprobación |
| [Backlog](backlog.yaml): 11 historias, 41 tareas, 17 oleadas | T03 | Esquema válido |
| [ADR 0001: plantilla `ml_panel_temporal`](docs/adr/0001-plantilla-ml-panel-temporal.md) y [borrador de `project.yaml`](docs/project.kkbox.yaml) | T07 | Propuesta |
| [Tareas nuevas del catálogo](config/extra/roles.kkbox.yaml) | — | 13 tareas, entre ellas el control de fuga temporal |

## Empezar

```bash
pip install -e ".[dev]"                       # instala agentic-dev-team como dependencia
python scripts/sync_config.py                 # config/ = framework + tareas del caso
agentic --config config plan backlog.yaml --why
agentic --config config explain backlog.yaml
agentic --config config run backlog.yaml --mode validate --approvals approvals.yaml
```

Para trabajar con Claude Code, instala el adaptador desde el framework:
`scripts/install_adapter.sh claude-code /ruta/a/kkbox-churn-agents`.

## Datos

Los datos de la competición **no están ni estarán en este repositorio**. Para
descargarlos hay que aceptar las reglas de la competición en Kaggle con una cuenta
propia y configurar la CLI de Kaggle en tu máquina:

```bash
kaggle competitions download -c kkbox-churn-prediction-challenge -p project/data/raw
```

Ficheros que usa la primera versión: `members_v3.csv`, `transactions.csv`,
`transactions_v2.csv`, `train.csv`, `train_v2.csv` y `sample_submission_v2.csv`. Los
registros de uso diarios (unos 30 GB) quedan fuera.

## Estructura

```
00-brief.md          petición de negocio (inventada)
backlog.yaml         historias y tareas: fuente de verdad del orquestador
approvals.yaml       aprobaciones humanas
config/extra/        tareas nuevas del caso; config/ se genera con scripts/sync_config.py
docs/                documento funcional, historias, ADR, borrador de project.yaml
project/             el proyecto, cuando T05 aplique la plantilla
kaggle/              envío y notebook (T35-T39)
```

## Licencia

Código y documentos: MIT. Datos: según las reglas de la competición de Kaggle.
