# Documento funcional: riesgo de no renovar, momento y acción

> Generado por el agente de producto (nivel frontier) a partir de `00-brief.md`.
> Estado: **pendiente de aprobación** (ver `approvals.yaml`). Las cifras económicas
> son supuestos marcados como tales. Los umbrales marcados [provisional] se fijan
> **antes** de ver los datos; aprobar este documento es aprobarlos.

## Objetivo

Cada mes, antes de que caduquen las suscripciones de ese mes, decidir qué acción
añadir a cada suscriptor (ninguna, oferta, atención prioritaria o contacto de cuidado)
para que renueve, sin cambiar precios y sin empeorar a nadie el servicio estándar.

Métrica de éxito principal: **valor esperado de la política** en una evaluación
fuera de muestra **en el tiempo** (meses posteriores a los usados para aprender),
mayor que el de las políticas triviales: no hacer nada, actuar con todos y actuar con
los de más riesgo.

Lo que este caso añade al de Telco, y el motivo de hacerlo:

| Telco (foto fija) | KKBox (datos con fechas) |
|---|---|
| Una fila por cliente | Una fila por suscriptor y mes de caducidad (panel) |
| Etiqueta dada | Etiqueta derivada de las transacciones con la regla oficial y contrastada |
| Validación cruzada estratificada | Ventana deslizante en el tiempo y validación agrupada por cliente |
| Sin riesgo de fuga temporal | Control explícito de fuga, con un validador que lo comprueba |
| Probabilidad de baja | Probabilidad de no renovar y tiempo hasta la baja (supervivencia) |
| Valor del cliente con una cuota fija | Valor con el importe pagado, la duración del plan y el riesgo por ciclo |

## Alcance

Dentro:
- Ingesta de `members_v3.csv`, `transactions.csv` y `transactions_v2.csv`, con contrato
  y rangos de fechas comprobados.
- Etiqueta de no renovación por suscriptor y caducidad, derivada de las transacciones.
- Panel por cortes mensuales, con variables calculadas solo con información anterior
  al corte.
- Modelo de riesgo de no renovar con validación temporal honesta, y modelo de
  supervivencia como comparación.
- Regla de decisión por cliente (qué acción, si alguna) con valor del cliente y
  experimento **simulado** de efectos, más el diseño del experimento real.
- API REST y herramienta MCP de puntuación, desde la plantilla del framework.
- Envío fuera de plazo a la competición, si Kaggle lo admite, y notebook público.
- Extracción de la plantilla `ml_panel_temporal` y propuesta al framework.

Fuera (explícitamente):
- Registros de uso diarios: `user_logs.csv` (unos 30 GB) y `user_logs_v2.csv` (solo
  marzo de 2017, no sirve para un panel). Se valoran en una segunda versión.
- Cambios de precio o de tarifa, y cualquier acción que reduzca el servicio estándar.
- Integración real con un CRM o con KKBox; la petición es inventada.
- Reentrenamiento automático y vigilancia de deriva en producción (se mide la
  estabilidad en el pasado, no se monta la operación).
- Optimizar la clasificación de Kaggle a costa de la validación honesta.

## Usuarios

| Usuario | Para qué decisión | Cómo lo usa |
|---|---|---|
| Responsable de retención | Qué hacer este mes con los que caducan | Lista mensual con riesgo, valor y acción |
| Equipo de datos | Si puede fiarse de la métrica | Informes de fuga, ventana deslizante y calibración |
| Equipo de CRM | Integrar la puntuación | API `/predict` |
| Asistentes internos (agentes) | Responder "¿qué hago con este suscriptor?" | Herramienta MCP |
| Delegado de protección de datos | Aprobar el uso | Informe de cumplimiento y análisis de riesgos de IA |
| Comunidad de Kaggle | Aprender el método | Notebook público |

## Requisitos funcionales

1. **RF-1 Ingesta.** Cargar los tres ficheros, convertirlos a Parquet y rechazarlos si
   no cumplen el contrato de columnas y tipos. Informar de filas, duplicados y rango de
   fechas de cada fichero.
2. **RF-2 Etiqueta.** Para cada suscriptor y fecha de caducidad, marcar baja si no hay
   una transacción que renueve la suscripción en los 30 días siguientes a la caducidad
   (definición oficial de la competición). Medir la concordancia con `train.csv` y
   `train_v2.csv` y explicar los desacuerdos.
3. **RF-3 Panel.** Para cada corte mensual *c* (día 1 del mes), la población son los
   suscriptores cuya última caducidad conocida en *c* cae en el mes que empieza en *c*.
   Las variables se calculan solo con eventos de fecha estrictamente anterior a *c*. La
   etiqueta se resuelve en caducidad + 30 días y nunca entra en las variables.
4. **RF-4 Control de fuga.** Comprobar de forma automática que cambiar o borrar
   cualquier evento posterior al corte no cambia ninguna variable, y que una variable
   trampa (canario) con información futura se detecta.
5. **RF-5 Riesgo.** Estimar la probabilidad de no renovar de cada fila del panel.
6. **RF-6 Supervivencia.** Estimar el riesgo por ciclo de renovación y compararlo con
   el clasificador en la misma partición temporal.
7. **RF-7 Valor del cliente.** Calcular el valor esperado de cada suscriptor con el
   importe pagado, la duración del plan y el riesgo de no renovar en cada ciclo.
8. **RF-8 Decisión.** Elegir la acción por suscriptor (ninguna, oferta, atención
   prioritaria, contacto de cuidado) por valor esperado. Ninguna acción cambia precios.
   No contactar por defecto a quien tiene renovación automática activa salvo que el
   experimento muestre que compensa (riesgo de "despertar" a quien no iba a irse).
9. **RF-9 Servicio.** Exponer riesgo, valor y acción por API y por MCP con el mismo
   contrato, rechazando entradas fuera de contrato.
10. **RF-10 Publicación.** Generar el envío para el conjunto de prueba de la competición
    (caducidades de abril de 2017, corte 1 de abril) y un notebook que reproduzca las
    métricas del informe.
11. **RF-11 Plantilla.** Extraer `ml_panel_temporal` del proyecto cuando sus tests pasen
    y proponerla a agentic-dev-team.

### Diseño de la validación temporal

- **Fuera de muestra en el tiempo (ventana deslizante con origen móvil).** Para cada
  mes de prueba *k*, se entrena solo con filas cuya etiqueta estaba resuelta antes del
  corte de *k* (caducidad + 30 días < corte de *k*). Con cortes mensuales eso deja,
  como mínimo, un mes de separación entre lo último que se aprende y lo que se evalúa.
- **Ajuste interno agrupado por cliente.** Dentro de la ventana de entrenamiento, la
  validación cruzada para elegir hiperparámetros agrupa por suscriptor: el mismo
  suscriptor nunca está a la vez en una partición de ajuste y en la de comprobación.
- **Dos lecturas del resultado.** Todos los suscriptores del mes de prueba, y solo los
  que el modelo no vio nunca (para saber cuánto debe a conocer al cliente).
- **La configuración oficial, medida.** En la competición, `train_v2` etiqueta las
  caducidades de marzo de 2017 y `transactions_v2` llega al 31 de marzo, así que puede
  contener la propia renovación. Hipótesis: entrenar así infla la métrica. T13 lo mide
  comparando con el corte honesto (1 de marzo) y lo publica, sea cual sea el resultado.

## Requisitos no funcionales

- **RNF-1 Portátil.** Todo el flujo corre en un portátil con 16 GB de RAM en menos de
  30 minutos [objetivo], con Parquet y un motor por columnas (DuckDB o Polars).
- **RNF-2 Reproducible.** Semillas fijas; configuración en `project/project.yaml`;
  los cortes y umbrales se leen de ahí, no del código.
- **RNF-3 Tests sin datos reales.** Panel sintético con el mismo esquema y fechas,
  con fugas plantadas a propósito para comprobar que se detectan.
- **RNF-4 Sin datos ni secretos en el repositorio.** Los datos de la competición no se
  redistribuyen; el token de Kaggle no lo toca ningún agente.
- **RNF-5 Latencia.** p95 de `/predict` por debajo de 200 ms en local.

## Datos

Fuente: *WSDM - KKBox's Churn Prediction Challenge* (Kaggle, 2017-2018), datos donados
por KKBOX. Uso sujeto a las reglas de la competición, que Gabriel acepta con su cuenta.

| Fichero | Contenido | Uso |
|---|---|---|
| `members_v3.csv` | Ciudad, edad (`bd`), género, vía de registro, fecha de registro | Variables de alta; `bd` y `gender` solo se registran |
| `transactions.csv` | Pagos y renovaciones hasta el 28-02-2017 (según la competición) | Historia, etiqueta y variables |
| `transactions_v2.csv` | Actualización hasta el 31-03-2017 | Último mes de historia y corte de abril |
| `train.csv`, `train_v2.csv` | Etiquetas oficiales de febrero y marzo de 2017 | Contraste de la etiqueta derivada |
| `sample_submission_v2.csv` | Suscriptores de prueba (caducidades de abril de 2017) | Envío a la competición |

Columnas de transacciones: método de pago, días del plan, precio de lista, importe
pagado, renovación automática, fecha de transacción, fecha de caducidad y cancelación.

Corrección al plan de arranque: `transactions_v2.csv` por sí solo cubre poco más que el
último mes; para un panel de unos dos años hace falta también `transactions.csv`. T08
mide los rangos reales y, si no coinciden con esto, se corrige este documento.

Qué meses se pueden etiquetar: con transacciones hasta el 31-03-2017, una caducidad
solo se resuelve si caducidad + 30 días cae antes de esa fecha. Las caducidades hasta
febrero de 2017 se etiquetan con las transacciones; las de marzo, con `train_v2`
(etiqueta oficial, reservadas como prueba final que no se usa para elegir nada); las
de abril son el conjunto de prueba de la competición, sin etiqueta.

Limitaciones conocidas o esperadas, a medir en T09:
- `bd` (edad) tiene valores imposibles; el género falta en buena parte de los socios.
- Hay transacciones duplicadas y cancelaciones que cambian la caducidad.
- La etiqueta derivada no coincidirá al 100 % con la oficial: un trabajo reciente que
  la reconstruye de las transacciones informa de un 92,1 % de concordancia con
  `train_v2` (arXiv 2607.00473). El umbral de T10 (≥ 0,90) parte de esa referencia.

## Riesgos

Resumen; el análisis completo sigue la guía de Gabriel basada en la escala de gravedad
del MIT AI Incident Tracker (T29). Gravedades propuestas, sin contrastar todavía con los
umbrales oficiales vigentes.

| Riesgo | Categoría MIT | Gravedad propuesta | Mitigación |
|---|---|---|---|
| Fuga temporal: métricas que no se repiten el mes siguiente | Pérdidas económicas; epistémico | Sustancial | Lectura única de eventos con corte, validador de perturbación y canario, ventana deslizante |
| Etiqueta derivada mal construida | Epistémico | Sustancial | Contraste con las etiquetas oficiales y explicación de desacuerdos |
| La edad o el género influyen en quién recibe acciones extra | Trato diferencial | Menor a sustancial (sin determinar) | `bd` y `gender` fuera del modelo, comprobado en el modelo guardado; proporción de acciones por grupo |
| Decidir con efectos simulados como si fueran reales | Pérdidas económicas; epistémico | Sustancial | Marcado SIMULADO en código, informes y notebook; bloqueo hasta el experimento real |
| Contactar a quien renueva solo y provocar su baja | Pérdidas económicas | Menor | Sin contacto por defecto a la renovación automática; medirlo en el experimento |
| Uso de datos de la competición fuera de sus reglas | Privacidad (y riesgo de ejecución) | Sin determinar | No redistribuir datos; revisar reglas antes de publicar (T37) |

Riesgos de ejecución (no son categorías del MIT): volumen de datos en un portátil,
cambios de esquema entre `transactions` y `transactions_v2`, y que Kaggle no admita
envíos fuera de plazo en esta competición.

## Métricas de éxito

| Métrica | Umbral | Dónde se comprueba |
|---|---|---|
| Concordancia de la etiqueta derivada con `train_v2` | ≥ 0,90 [provisional] | `reports/labels.json` |
| Variables que cambian al perturbar eventos posteriores al corte | 0 | `reports/leakage.json` |
| Canario de fuga detectado | Sí | `reports/leakage.json` |
| Mejora de log loss frente a la tasa histórica por plan | ≥ 20 % [provisional] | `reports/metrics.json` |
| Desviación de la ROC-AUC entre meses de prueba | ≤ 0,03 [provisional] | `reports/metrics.json` |
| Caída de ROC-AUC entre el primer y el último mes de prueba | ≤ 0,05 [provisional] | `reports/metrics.json` |
| Diferencia máxima de calibración por decil | ≤ 0,05 [provisional] | `reports/metrics.json` |
| Índice de concordancia del modelo de supervivencia | ≥ 0,70 [provisional] | `reports/survival.json` |
| Ahorro frente a la mejor política trivial | > 0 € | `reports/metrics.json` |
| Atributos sensibles en el modelo | 0 | `reports/compliance.json` |
| Latencia p95 de `/predict` | ≤ 200 ms | `reports/perf.json` |

Supuestos económicos [supuesto]: margen del 50 % sobre el importe pagado; coste de la
oferta, 1 mes de plan; atención prioritaria, 0,5 €; contacto de cuidado, 3 €. El valor
del cliente usa el importe pagado y la duración del plan de su última transacción.
