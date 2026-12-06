# kkbox-churn-agents

**Segundo caso de [agentic-dev-team](https://github.com/gvalverd/agentic-dev-team): la
misma pregunta que en Telco (a quién atender y cómo), ahora con datos que tienen fechas.**

El caso Telco era una foto fija. KKBox (WSDM Cup 2018) trae dos años largos de
transacciones de suscripción, y con ellas tres trampas que una foto fija no tiene:
etiquetas que hay que construir, variables que pueden mirar el futuro sin que nadie se
dé cuenta y validaciones que mezclan meses. Este repositorio las resuelve con el mismo
equipo de agentes, el mismo esquema de roles y validadores y un validador nuevo de fuga
temporal.

Además separa la baja comercial de la inactividad con los registros de uso, elige el
horizonte de la baja con datos, y estima el efecto real de los descuentos con un modelo
bayesiano jerárquico cuyo prior viaja por la vecindad de un mapa autoorganizado (SOM):
cada perfil tiene su distribución y un perfil nuevo toma prestado de los parecidos.

## Estado

Fase de **definición**. Pendiente de aprobación humana antes de empezar la ingesta.

| Entregable | Tarea | Estado |
|---|---|---|
| [Petición de negocio](00-brief.md) | — | Inventada para el caso, marcada como tal |
| [Documento funcional](docs/01-documento-funcional.md) | T01 | Pendiente de aprobación |
| [Historias de usuario](docs/02-historias-de-usuario.md) | T02 | Pendiente de aprobación |
| [Backlog](backlog.yaml): 15 historias, 50 tareas, 18 oleadas | T03 | Esquema válido |
| [ADR 0001: plantilla `ml_panel_temporal`](docs/adr/0001-plantilla-ml-panel-temporal.md) y [borrador de `project.yaml`](docs/project.kkbox.yaml) | T07 | Propuesta |
| [Tareas nuevas del catálogo](config/extra/roles.kkbox.yaml) | — | 22 tareas: fuga temporal, horizonte, actividad, SOM, efecto del descuento, reutilización... |
| [Registro de activos reutilizables](assets.yaml) | T49 | 11 activos, entre ellos la librería propia `bayes-som` |

## Empezar

En WSL (recomendado, con el repositorio en tu home de Linux, no en `/mnt/c`):

```bash
bash scripts/setup_wsl.sh             # entorno, framework al lado, config y adaptador
bash scripts/setup_wsl.sh --datos     # además descarga los datos (tus credenciales de Kaggle)
source .venv/bin/activate && claude   # y dentro: /oleada 4  o  /tarea T05
```

A mano:

```bash
git clone https://github.com/gvalverd/agentic-dev-team ../agentic-dev-team
pip install -e "../agentic-dev-team[dev]" && pip install -e . --no-deps
python scripts/sync_config.py                 # config/ = framework + tareas del caso
python scripts/sync_adapter.py                # .claude/ con subagentes y /tarea, /oleada
agentic --config config plan backlog.yaml --why
agentic --config config explain backlog.yaml
agentic --config config run backlog.yaml --mode validate --approvals approvals.yaml
```

`.claude/` (subagentes de los doce roles con el catálogo ampliado, comandos `/tarea` y
`/oleada`, hooks de seguridad y ruff) se genera con `scripts/sync_adapter.py`: no se
edita a mano.

## GitHub: issues y Project

`scripts/sync_github.py` convierte el backlog en issues (una por historia y una por
tarea, enlazadas como sub-issues, con nivel, motivos del enrutado y validadores) y en un
GitHub Project con campos Oleada, Rol, Nivel e Historia. El backlog sigue siendo la
fuente de verdad: se edita el YAML y se vuelve a sincronizar. La primera vez,
`bash scripts/publicar_github.sh` crea el repositorio, lo sube y monta el Project.

Trabajo diario en VS Code con WSL: [docs/vscode-wsl.md](docs/vscode-wsl.md).

## Datos

Los datos de la competición **no están ni estarán en este repositorio**. Para
descargarlos hay que aceptar las reglas de la competición en Kaggle con una cuenta
propia y configurar la CLI de Kaggle en tu máquina:

```bash
kaggle competitions download -c kkbox-churn-prediction-challenge -p project/data/raw
```

Ficheros: `members_v3.csv`, `transactions.csv`, `transactions_v2.csv`,
`user_logs.csv` y `user_logs_v2.csv` (unos 30 GB, se agregan por mes con DuckDB),
`train.csv`, `train_v2.csv` y `sample_submission_v2.csv`.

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
