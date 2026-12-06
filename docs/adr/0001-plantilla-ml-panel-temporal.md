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
6. **Actividad agregada fuera de memoria.** Los registros de uso diarios se convierten
   una vez a Parquet con DuckDB y se agregan por suscriptor y mes; el panel solo ve los
   agregados, siempre a través de `events_before`.
7. **Heterogeneidad con estructura: SOM + modelo jerárquico.** `som.py` entrena un mapa
   por ventana con historia anterior al corte; `effect.py` estima el efecto del
   tratamiento por celda con un prior correlado por la vecindad del mapa (campo de
   Markov intrínseco sobre la rejilla), y lo compara con un prior plano y uno global.
   El mapa no es un SOM de Kohonen genérico: es el modelo bayesiano del borrador de
   Valverde y Mira (activo A04), con los pesos de los nodos como campo gaussiano cuya
   correlación decae con la distancia en el mapa. Su código R no ejecuta, así que se
   reimplementa la especificación en Python; los datos de pacientes de ese repositorio
   no se tocan.
   Un perfil nuevo se proyecta en el mapa; si su error de cuantización supera un
   cuantil fijado, se marca como poco conocido y su intervalo se amplía. Es la idea del
   SOM funtorial de la tesis de Gabriel aplicada a decidir: la topología del mapa
   transporta información entre perfiles parecidos.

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
| `survival.py` | (no existe) | Tiempo discreto por ciclo con tres desenlaces (renueva, vuelve tras hueco, se pierde) y Cox como referencia |
| `activity.py` | (no existe) | Registros de uso a Parquet y agregados mensuales con DuckDB |
| `horizon.py` | (no existe) | Cohortes de caducidad, curva de regreso y comparación de horizontes |
| `som.py` | (no existe) | Mapa por ventana, asignación de celdas y regla de perfil poco conocido |
| `effect.py` | (no existe) | Efecto del tratamiento observado: jerárquico con prior por vecindad, varios horizontes, sensibilidad |
| `lead_time.py`, `inactivity.py` | (no existe) | Antelación e historia necesarias; estudio de inactivos que pagan |
| `ltv.py`, `decision.py`, `uplift.py` | Cuota fija | Se extienden los de Telco (A01): valor con la supervivencia por ciclo; umbral de coste de `agents-under-uncertainty` (A03); acciones no observadas simuladas |
| `structure.py` | (no existe) | Llama a `dbnR` (A06) con Rscript sobre agregados exportados: estructura temporal como hipótesis para el ajuste |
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
- `test_survival_*`: censura correcta al final de los datos y regresos tras hueco.
- `test_logs_*`: agregados mensuales y corrección de valores imposibles.
- `test_som_*`: el mapa no ve variables posteriores al corte ni atributos sensibles.
- `test_effect_*`: el tratamiento nunca sale de la transacción de renovación y el
  modelo recupera un efecto plantado en datos sintéticos.
- `test_unseen_*`: celdas apartadas predichas solo con sus vecinas.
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
4. **k-means y un prior distinto fijado a mano por grupo** en vez de SOM y modelo
   jerárquico. Más simple, pero los grupos no tienen vecindad (una celda con pocos
   datos solo puede tomar de la media global) y los priors a mano usan los datos dos
   veces o meten opinión sin contrastar. Se usa como referencia (prior global) en la
   comparación.
5. **Proceso gaussiano o bosque causal directamente sobre las variables**, sin mapa.
   Potente, pero menos interpretable para negocio y más caro con millones de filas;
   queda como comparación opcional si el tiempo lo permite.
6. **Un tipo de validador `temporal_leakage` en el framework.** Más legible en
   `roles.yaml`, pero acopla el framework a una forma concreta de panel. Por ahora,
   `command` + `metric_threshold`; si un segundo caso con fechas repite el patrón, se
   propone en el mismo pull request que la plantilla (T41).

## Consecuencias

- Positivas: la fuga se prueba en cada CI con datos sintéticos; el siguiente caso con
  fechas (por ejemplo, una competición activa) empieza desde la plantilla; las tareas
  nuevas de `config/extra/roles.kkbox.yaml` pasan de agente a plantilla.
- Negativas: el modelo bayesiano jerárquico es caro con millones de filas: se ajusta
  sobre muestras estratificadas por mes y celda, y se dice el tamaño. El panel multiplica filas (un suscriptor aparece en cada mes en que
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
