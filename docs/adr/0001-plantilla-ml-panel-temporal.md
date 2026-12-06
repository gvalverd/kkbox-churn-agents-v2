# ADR 0001: de ml_tabular a ml_panel_temporal

> Rol: arquitecto de software (nivel frontier). Tarea T07. Estado: **propuesta**.
> Se acepta cuando T11 tenga los tests del panel sintético y T13 pase en verde.

## Contexto

`ml_tabular` se extrajo del caso Telco: una fila por cliente, una etiqueta dada,
validación cruzada estratificada. Sirve tal cual para la API, la herramienta MCP, los
tests de contrato, el rendimiento y la observabilidad, pero no para lo que cambia con
fechas:

- la unidad es **(suscriptor, corte)**, no el suscriptor;
- la etiqueta hay que **derivarla** de los eventos y solo se conoce pasado un tiempo;
- cualquier variable puede usar, sin querer, información posterior al corte;
- la validación tiene que respetar el orden del tiempo y la identidad del cliente.

El framework tiene una regla: las plantillas **se extraen** de un proyecto que funciona,
no se diseñan en abstracto (`docs/aprende/05-plantillas-y-utilidades.md`). Por eso este
ADR no escribe la plantilla: fija su contrato para que el proyecto KKBox se construya
ya con esa forma y la extracción (T40) sea mecánica.

## Decisión

1. **Partir de `ml_tabular`** (T05) para todo lo que no depende del tiempo y sustituir
   los módulos de datos, variables, etiqueta y validación por los de esta tabla.
2. **Una única puerta de lectura de eventos.** Ningún módulo lee eventos directamente:
   todos llaman a `events_before(table, cutoff)`, que devuelve solo filas con fecha
   estrictamente anterior al corte. Es la regla 1 de `CLAUDE.md`, y hace que el control
   de fuga sea comprobable.
3. **Fuga temporal comprobada por comportamiento, no por revisión.** `leakage.py`
   altera o borra al azar todos los eventos posteriores a cada corte, recalcula el panel
   y exige que no cambie ninguna variable. Además construye una variable canario con la
   fecha de renovación y exige que el control la detecte (si no la detecta, el control
   no sirve). Se valida con `command` + `metric_threshold`: no hace falta un tipo de
   validador nuevo en el framework.
4. **Partición temporal en un solo módulo** (`splits.py`): origen móvil con la
   condición "etiqueta resuelta antes del corte de prueba" y, dentro de la ventana de
   entrenamiento, `GroupKFold` por cliente para ajustar hiperparámetros. Los mismos
   índices sirven al clasificador y al modelo de supervivencia.
5. **Todo lo que cambia entre casos, en `project.yaml`**: tablas de eventos y su
   columna de fecha, regla de la etiqueta, frecuencia y rango de cortes, ventanas de las
   variables, atributos sensibles, supuestos económicos y acciones. Borrador para KKBox
   en [`../project.kkbox.yaml`](../project.kkbox.yaml).

| Módulo | En `ml_tabular` | En `ml_panel_temporal` |
|---|---|---|
| `data.py` | Descarga un CSV | Convierte varios CSV grandes a Parquet con contrato y rangos de fechas |
| `quality.py` | Nulos y tipos | Además duplicados de eventos, fechas imposibles, solapes de caducidad |
| `labels.py` | (no existe) | Etiqueta por regla configurable (aquí, 30 días tras caducar) y contraste con etiquetas oficiales |
| `timeline.py` | (no existe) | `events_before(table, cutoff)`: la única puerta a los eventos |
| `panel.py` | (no existe) | Población por corte y variables por ventanas (30, 90, 365 días, desde siempre) |
| `features.py` | Columnas del CSV | Declaración de variables: tabla, ventana y agregado; sin acceso directo a datos |
| `splits.py` | `train_test_split` estratificado | Origen móvil + grupos por cliente |
| `leakage.py` | (no existe) | Perturbación posterior al corte, canario y medida de la configuración oficial |
| `train.py` | Validación cruzada estratificada | Métricas por mes de prueba, estabilidad y calibración por mes |
| `survival.py` | (no existe) | Riesgo por ciclo de renovación (tiempo discreto) y Cox como referencia |
| `ltv.py`, `decision.py`, `uplift.py` | Cuota fija | Importe pagado y duración del plan; renovación automática aparte |
| `api.py`, `mcp_server.py`, `schema.py`, `service.py`, `perf.py`, `compliance.py` | Igual | Igual, con el contrato nuevo |

Tests que trae la plantilla (con un panel sintético de 2.000 suscriptores y 24 meses
generado por `conftest.py`, sin datos reales):

- `test_label_*`: casos límite de la regla (renovación el día 30 y el 31, cancelación
  antes de caducar, varias transacciones el mismo día).
- `test_panel_*`: población por corte y que ninguna variable ve el futuro.
- `test_leakage_*`: la perturbación no cambia nada; el canario se detecta; una fuga
  plantada en una variable de verdad también.
- `test_model_*`: la partición nunca entrena con etiquetas sin resolver ni mezcla
  clientes en el ajuste interno.
- `test_survival_*`: censura correcta al final de los datos.
- Los de contrato, MCP, adversarios y rendimiento, heredados de `ml_tabular`.

## Alternativas

1. **Seguir con `ml_tabular` y una variable de fecha.** Rápido, pero deja la fuga a la
   disciplina de quien escribe cada variable y no cambia la validación. Es justo el
   error que el caso quiere enseñar. Descartada.
2. **Herramientas de "feature store" con consultas "as of"** (Feast u otras). Resuelven
   la puerta temporal, pero añaden infraestructura que un portátil y un caso didáctico
   no necesitan, y esconden el mecanismo que queremos mostrar. Se anota como evolución
   para un cliente real.
3. **Escribir ya la plantilla y generar el proyecto desde ella.** Contradice la regla
   del framework y obligaría a corregir la plantilla con cada sorpresa de los datos.
   Descartada: primero el proyecto, luego la extracción.
4. **Un tipo de validador `temporal_leakage` en el framework.** Más legible en
   `roles.yaml`, pero acopla el framework a una forma concreta de panel. Por ahora,
   `command` + `metric_threshold`; si un segundo caso con fechas repite el patrón, se
   propone en el mismo pull request que la plantilla (T41).

## Consecuencias

- Positivas: la fuga se prueba en cada CI con datos sintéticos; el siguiente caso con
  fechas (por ejemplo, una competición activa) empieza desde la plantilla; las tareas
  nuevas de `config/extra/roles.kkbox.yaml` pasan de agente a plantilla.
- Negativas: el panel multiplica filas (un suscriptor aparece en cada mes en que
  caduca) y el cálculo por cortes es más lento que una foto fija; hace falta Parquet y un
  motor por columnas. La puerta única obliga a reescribir cualquier variable "rápida"
  que lea los datos por su cuenta.
- Cambios necesarios en agentic-dev-team (van en T41): `scripts/make_template.py`
  tiene fijados el origen (`examples/churn/project`), el destino (`ml_tabular`) y el
  paquete (`churn`); hay que admitir `--src`, `--name` y `--package`. El validador
  `publish_kaggle` fija el nombre del notebook de Telco; aquí se añadió
  `publish_kaggle_temporal` y convendría parametrizarlo.
- Coste de revertir: bajo mientras no se haya extraído la plantilla (los módulos nuevos
  son independientes de la API); medio después, porque otros casos dependerán de ella.
