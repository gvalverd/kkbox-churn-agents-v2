# Arranque de la implementación de KKBox

> Para la sesión que programa en el PC (WSL). Estado del 7 de diciembre de 2026, 19:20,
> `main` en `40e359d`. Lo mantiene la sesión que lleva el backlog y la documentación.

## Reparto de trabajo

| Quién | Qué toca |
|---|---|
| Sesión del backlog | `backlog.yaml`, historias, `approvals.yaml`, `assets.yaml` y documentos de `docs/` |
| Sesión del PC | Código (`project/`, `scripts/`), ejecución de tareas, informes de `project/reports/` |
| Gabriel | Fusiona los pull requests, aprueba y descarga los datos |

Si una tarea necesita cambiar el backlog o un documento de definición, se pide a Gabriel y
no se edita desde la rama de código.

## 1. Actualiza `main` antes de nada

```bash
cd ~/proyectos/kkbox-churn-agents-v2   # o donde lo tengas
git checkout main && git pull
```

Tu copia está en `b582b76` y le faltan los pull requests #67 y #68. Con ellos:

- **Todas las aprobaciones están dadas** (7-12-2026): T01, T02, T28, T29, T35, T37
  (condicionada a las reglas de Kaggle), T38, T39, T41, T43, T44 y T51. La regla del
  `CLAUDE.md` sobre T01 y T02 antes de la ingesta ya se cumple.
- Historia HU-15 (datos de ejemplo), con T51 y T52.

## 2. Prepara el entorno

```bash
bash scripts/setup_wsl.sh          # venv, framework hermano, bayes-som si está al lado
source .venv/bin/activate
python scripts/sync_config.py && python scripts/sync_adapter.py
agentic --config config plan backlog.yaml
```

`setup_wsl.sh` clona `agentic-dev-team` como carpeta hermana e instala `../bayes-som/python`
en modo editable si existe. Avisa si el proyecto está bajo `/mnt/c`: con 30 GB de registros
de uso, trabaja en el disco de WSL.

## 3. Datos

Los descarga **Gabriel** con su cuenta. Ningún agente lee, escribe ni pide el token.

```bash
bash scripts/setup_wsl.sh --datos   # usa ~/.kaggle/kaggle.json de Gabriel; descarga en data/raw
```

`data/` y `project/data/` están en `.gitignore`.

**Reglas de la competición** (leídas el 7-12-2026, sección 7):
- Los datos solo pueden usarse para la competición, los foros de Kaggle, la investigación
  académica y la educación.
- No se transmiten, duplican, publican ni redistribuyen.
- El código sí puede publicarse.

En la práctica:
- **Ninguna fila de datos en Git**, ni en notebooks con salidas, ni en informes, ni en
  fixtures de pruebas. Las pruebas usan datos sintéticos.
- Los informes de `project/reports/` solo llevan agregados.

## 4. Qué está hecho y qué falta antes de la ingesta

Validación del 7-12-2026 con `agentic --config config run backlog.yaml --mode validate --only <ID> --approvals approvals.yaml`:

| Tarea | Estado | Qué falta |
|---|---|---|
| T01, T02, T07 | Pendiente | Solo el juez LLM, que no se ejecuta en modo `validate`: lánzalas en modo `live` |
| T03, T49 | Terminada | — |
| T04 | Falla | `project/reports/forecast.json` (previsión de plazo) |
| T05 | Falla | Aplicar la plantilla: `project/pyproject.toml`, `project/src`, `project/tests` |
| T06 | Falla | `docs/03-modelo-de-datos.md` (modelo de datos) |
| T28 | Falla | `docs/04-cumplimiento.md` (AI Act, RGPD y reglas de la competición) |

T08 depende de T05 y T06. **El camino crítico hasta la ingesta es T05 y T06**, y luego T08.

T06 y T28 son documentos de definición. Según el reparto los escribe la sesión del backlog;
pídeselos a Gabriel si llegas a ellos antes.

## 5. Orden por oleadas hasta T46

```
Oleada 4   T04, T06, T49 (hecha)
Oleada 5   T05, T07, T28
Oleada 6   T08 (ingesta), T11, T30, T31
Oleada 7   T09, T42 (registros de uso con DuckDB)
Oleada 8   T10 (etiqueta, regla oficial de 30 días)
Oleada 9   T12 (panel), T44
Oleada 10  T13 (fuga temporal), T50
...        T46 (SOM), T47 (efecto del descuento), T48 (perfiles nuevos)
```

`agentic --config config plan backlog.yaml --why` da la lista completa y el modelo de cada
tarea. Haz una rama por tarea, commits con el ID, y da la tarea por terminada solo cuando su
validación pase.

## 6. Reglas que no se negocian

1. **Ninguna variable usa información posterior a su corte.** Toda lectura de eventos pasa
   por `events_before(cutoff)`.
2. **La etiqueta no se toca para mejorar la métrica** (T10, regla oficial de 30 días).
3. **Datos y credenciales fuera del repositorio.**
4. **Reutiliza antes de escribir.** Las tareas con `reuse:` exigen
   `project/reports/reuse.json`, y `scripts/check_reuse.py --task <ID>` lo comprueba. A11
   (bayes-som) entra en T46, T47, T48 y T51.

## 7. bayes-som en KKBox

T46 está al final de la cadena: necesita el panel (T12) y el control de fuga (T13). No hay
que saltarse el backlog. Si Gabriel quiere ver bayes-som sobre KKBox antes, lo decide él
expresamente, y ese experimento queda fuera del flujo y no cuenta como T46.
