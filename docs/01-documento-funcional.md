# Documento funcional: riesgo de no renovar, momento y acción

> Generado por el agente de producto (nivel frontier) a partir de `00-brief.md`.
> Estado: **pendiente de aprobación** (ver `approvals.yaml`). Las cifras económicas
> son supuestos marcados como tales. Los umbrales marcados [provisional] se fijan
> **antes** de ver los datos; aprobar este documento es aprobarlos.
> Versión 2 (6 dic 2026): añade horizonte y regreso, actividad e inactividad, segmentos
> SOM con prior por vecindad y efecto observado del descuento.

## Objetivo

Cada mes, antes de que caduquen las suscripciones de ese mes, decidir qué hacer con
cada suscriptor (nada, descuento u oferta, atención prioritaria o contacto de cuidado)
para maximizar su valor a lo largo del tiempo, sin cambiar tarifas y sin empeorar a
nadie el servicio estándar. "No hacer nada" es una decisión válida y a veces la mejor:
con quien renueva igual, con quien se va igual y con quien se iría si se le contacta.

Métrica de éxito principal: **valor esperado de la política a 6 meses** [provisional],
ingresos netos de lo que cuestan las acciones, en una evaluación fuera de muestra **en
el tiempo**, mayor que el de las políticas triviales: no hacer nada, actuar con todos y
actuar con los de más riesgo.

Lo que este caso añade al de Telco, y el motivo:

| Telco (foto fija) | KKBox (datos con fechas) |
|---|---|
| Una fila por cliente | Una fila por suscriptor y mes de caducidad (panel) |
| Etiqueta dada | Etiqueta derivada de las transacciones y horizonte elegido con datos (30, 45, 60, 90, 180 días) |
| Validación cruzada estratificada | Ventana deslizante en el tiempo y validación agrupada por cliente |
| Sin riesgo de fuga temporal | Control explícito de fuga, con un validador que lo comprueba |
| Sin uso del servicio | Actividad de escucha: separar baja comercial de inactividad, y cuándo se detecta |
| Probabilidad de baja | Supervivencia con tres estados (renueva, vuelve tras un hueco, se pierde) que alimenta el valor del cliente |
| Efectos de las acciones inventados | Efecto del descuento estimado con datos reales (observacional, bayesiano) y el resto simulado |
| Un modelo para todos | Segmentos SOM: cada perfil con su distribución, que toma prestado de sus vecinos del mapa |

## Alcance

Dentro:
- Ingesta de socios, transacciones y **registros de uso** (`user_logs.csv` y
  `user_logs_v2.csv`, unos 30 GB), estos agregados por suscriptor y mes con un motor
  que trabaja fuera de memoria.
- Etiqueta oficial (30 días) y etiquetas de negocio a otros horizontes; análisis por
  cohortes de regreso tras la baja.
- Estudio de los **inactivos que siguen pagando**: cuántos son, cómo se van y si
  conviene actuar con ellos.
- **Momento de detección**: con cuánta antelación y con cuánta historia se detecta la
  baja.
- Panel por cortes mensuales con variables anteriores al corte, modelo de riesgo con
  validación temporal y **supervivencia con varios estados** conectada al valor del
  cliente.
- **Segmentos SOM** entrenados solo con historia anterior al corte, usados como
  estructura del prior, bloques del experimento y monitor de deriva.
- **Efecto del descuento** por segmento con un modelo bayesiano jerárquico y prior por
  vecindad del mapa, a varios horizontes, con análisis de sensibilidad.
- Decisión con la distribución a posteriori; efectos de las acciones no observadas
  (atención prioritaria, contacto de cuidado) **simulados** y marcados como tales;
  diseño del experimento real.
- API REST y herramienta MCP; envío fuera de plazo y notebook público; extracción de
  la plantilla `ml_panel_temporal`.

Fuera (explícitamente):
- Cambios de tarifa, y cualquier acción que reduzca el servicio estándar.
- Cualquier política que dependa de que el suscriptor **no se dé cuenta** de que paga
  (por ejemplo, dificultar la cancelación o evitar a propósito que vea su uso).
- Variables de nivel diario en el modelo: los registros de uso entran agregados por mes.
- Integración real con un CRM o con KKBox; la petición es inventada.
- Reentrenamiento automático y vigilancia de deriva en producción (se mide en el
  pasado).
- Optimizar la clasificación de Kaggle a costa de la validación honesta.

## Usuarios

| Usuario | Para qué decisión | Cómo lo usa |
|---|---|---|
| Responsable de retención | Qué hacer este mes con los que caducan, y con quién no hacer nada | Lista mensual con riesgo, valor, acción y probabilidad de que compense |
| Responsable de negocio | Qué cuenta como baja y con qué horizonte | Informe de horizonte y regreso |
| Equipo de datos | Si puede fiarse de la métrica | Informes de fuga, ventana deslizante, calibración y perfiles nuevos |
| Equipo de CRM | Integrar la puntuación | API `/predict` |
| Asistentes internos (agentes) | Responder "¿qué hago con este suscriptor?" | Herramienta MCP |
| Delegado de protección de datos | Aprobar el uso | Cumplimiento, riesgos de IA y estudio de inactivos |
| Comunidad de Kaggle | Aprender el método | Notebook público |

## Requisitos funcionales

1. **RF-1 Ingesta.** Cargar socios y transacciones en Parquet con contrato de columnas y
   tipos; informar de filas, duplicados y rango de fechas de cada fichero.
2. **RF-2 Etiqueta.** Baja si no hay una transacción que renueve en los 30 días
   siguientes a la caducidad (definición oficial). Contraste con `train.csv` y
   `train_v2.csv` y explicación de los desacuerdos.
3. **RF-3 Panel.** Para cada corte mensual *c* (día 1), la población son los
   suscriptores cuya última caducidad conocida en *c* cae en el mes que empieza en *c*.
   Las variables usan solo eventos con fecha estrictamente anterior a *c*.
4. **RF-4 Control de fuga.** Alterar o borrar eventos posteriores al corte no cambia
   ninguna variable; una variable trampa (canario) con información futura se detecta.
5. **RF-5 Riesgo.** Probabilidad de no renovar de cada fila del panel.
6. **RF-6 Supervivencia con estados.** Riesgo por ciclo de renovación con tres
   desenlaces: renueva a tiempo, vuelve tras un hueco, se pierde; con censura al final
   de los datos. Comparado con el clasificador en la misma partición temporal.
7. **RF-7 Valor del cliente.** Valor esperado a 6, 12 y 24 meses con el importe pagado,
   la duración del plan y las probabilidades de la supervivencia por ciclo.
8. **RF-8 Decisión.** Elegir la acción por suscriptor con la distribución a posteriori:
   se actúa si la probabilidad de que la acción **no** compense es menor que
   c_no_actuar / (c_no_actuar + c_actuar_mal), la regla de Chow con costes asimétricos que
   ya está implementada y probada en `agents-under-uncertainty` (activo A03). El umbral
   sale de los costes, no se fija a mano, y solo vale si las probabilidades están
   calibradas (se mide en T15). Sin contacto por defecto a la renovación automática
   salvo que compense.
9. **RF-9 Servicio.** Riesgo, valor, acción y probabilidad de que compense por API y
   MCP con el mismo contrato; entradas fuera de contrato rechazadas.
10. **RF-10 Publicación.** Envío para el conjunto de prueba (caducidades de abril de
    2017, corte 1 de abril) y notebook que reproduzca las métricas del informe.
11. **RF-11 Plantilla.** Extraer `ml_panel_temporal` cuando los tests pasen y
    proponerla a agentic-dev-team.
12. **RF-12 Registros de uso.** Convertir `user_logs` a Parquet y agregarlos por
    suscriptor y mes (días activos, segundos, canciones únicas, proporción de canciones
    completas, días desde la última escucha), con los valores imposibles corregidos y
    contados.
13. **RF-13 Horizonte y regreso.** Por cohortes de caducidad, curva de regreso de los
    que se dan de baja (qué parte vuelve a los 45, 60, 90 y 180 días) y comparación de
    etiquetas a esos horizontes: cuánto cambia quién es "baja" y qué horizonte predice
    mejor la pérdida de valor a 6 meses. La etiqueta oficial se mantiene para Kaggle; la
    de negocio la decide una persona con este informe.
14. **RF-14 Inactividad.** Definir "inactivo que paga" **antes** de mirar la baja (por
    ejemplo, 0 días activos en los 30 días anteriores al corte con suscripción vigente);
    medir cuántos son, su baja, su respuesta al descuento y si conviene actuar con
    ellos.
15. **RF-15 Momento de detección.** Rendimiento del modelo según los días que faltan
    para la caducidad al puntuar y según los meses de historia disponibles.
16. **RF-16 Segmentos SOM.** Mapa autoorganizado **bayesiano** (modelo estocástico de
    Valverde y Mira: pesos de los nodos como campo gaussiano cuya correlación decae con la
    distancia en el mapa, pertenencia probabilística a los nodos), entrenado en cada
    ventana con historia anterior al corte, con la opción de dos capas por estratos para
    que los grupos pequeños no se diluyan. Se usa la librería `bayes-som` (Python y
    Scala/Spark), que implementa ese modelo y se publicará aparte. Cada suscriptor se asigna a su celda; un suscriptor nuevo
    también, y si está lejos de su celda (error de cuantización alto) se marca como
    perfil poco conocido y su incertidumbre se amplía.
17. **RF-17 Efecto del descuento.** Tratamiento: el ciclo **vigente** se pagó por
    debajo del precio de lista. Nunca se usa el descuento de la transacción de
    renovación, que forma parte del resultado. Control: mismo tipo de ciclo pagado a
    precio de lista. Resultado: ingresos netos y supervivencia a 3, 6 y 12 meses.
    Modelo bayesiano jerárquico con efectos por celda del SOM y prior correlado por la
    vecindad del mapa (la misma estructura de correlación del SOM bayesiano), comparado
    con un prior plano, con uno global y con un estimador doblemente robusto. Las
    variables de ajuste salen de una red bayesiana dinámica aprendida con `dbnR` y
    restricciones de orden temporal (T50), usada como hipótesis, no como prueba.

### Diseño de la validación temporal

- **Fuera de muestra en el tiempo (origen móvil).** Para cada mes de prueba *k*, se
  entrena solo con filas cuya etiqueta estaba resuelta antes del corte de *k*.
- **Ajuste interno agrupado por cliente.** Dentro de la ventana de entrenamiento,
  ningún suscriptor está a la vez en ajuste y en comprobación.
- **Dos lecturas.** Todos los suscriptores del mes de prueba, y solo los que el modelo
  no vio nunca.
- **Perfiles nunca vistos.** Se apartan celdas enteras del SOM: el modelo de efectos
  predice para ellas solo con sus vecinas, y se mide si los intervalos cubren lo
  observado.
- **La configuración oficial, medida.** `train_v2` etiqueta caducidades de marzo de
  2017 con transacciones hasta el 31 de marzo, que pueden incluir la propia renovación.
  T13 mide cuánto infla la métrica frente al corte honesto, y se publica.

### Qué dice y qué no dice el efecto del descuento

En los datos solo aparecen los descuentos **aceptados**, no las ofertas hechas y
rechazadas, ni otras acciones (atención, contactos). El modelo estima el efecto de
*haber tenido* un ciclo con descuento sobre lo que pasa después, no el de *ofrecerlo*.
Quién recibe descuentos tampoco es aleatorio (altas nuevas, ciertos planes y métodos de
pago). Por eso: análisis de sensibilidad a confusión no observada, comprobación de
solapamiento por celda, y el resultado se usa como **prior** del experimento real, no
como verdad.

## Requisitos no funcionales

- **RNF-1 Portátil.** Con 16 GB de RAM. Los registros de uso se convierten una vez
  (objetivo: menos de 90 minutos) con DuckDB fuera de memoria; el resto del flujo, en
  menos de 30 minutos [objetivo]. El SOM y el modelo bayesiano se ajustan sobre
  muestras estratificadas por mes si hace falta, y se dice el tamaño.
- **RNF-2 Reproducible.** Semillas fijas; cortes, horizontes, umbrales y tamaños del
  mapa en `project/project.yaml`.
- **RNF-3 Tests sin datos reales.** Panel sintético con fugas plantadas y un efecto del
  descuento conocido, para comprobar que el modelo lo recupera.
- **RNF-4 Sin datos ni secretos en el repositorio.** El token de Kaggle no lo toca
  ningún agente.
- **RNF-5 Latencia.** p95 de `/predict` por debajo de 200 ms en local.
- **RNF-6 Reutilizar antes que escribir.** `assets.yaml` registra el código, los modelos
  y los papers propios que ya existen (Telco, `agents-under-uncertainty`, el SOM
  bayesiano de Valverde y Mira, el SOM de dos capas, `dbnR`, el paper de Repsol). Cada
  tarea que cita un activo declara qué hizo con él, o por qué no lo usó, y un validador
  lo comprueba.

## Datos

Fuente: *WSDM - KKBox's Churn Prediction Challenge* (Kaggle, 2017-2018), datos donados
por KKBOX. Uso sujeto a las reglas de la competición, que Gabriel acepta con su cuenta.

| Fichero | Contenido | Uso |
|---|---|---|
| `members_v3.csv` | Ciudad, edad (`bd`), género, vía de registro, fecha de registro | Variables de alta; `bd` y `gender` solo se registran |
| `transactions.csv` | Pagos y renovaciones hasta el 28-02-2017 (según la competición) | Historia, etiqueta, descuento y valor |
| `transactions_v2.csv` | Actualización hasta el 31-03-2017 | Último mes y corte de abril |
| `user_logs.csv` | Escucha diaria por suscriptor (unos 30 GB) | Agregados mensuales de actividad |
| `user_logs_v2.csv` | Escucha diaria de marzo de 2017 | Último mes de actividad |
| `train.csv`, `train_v2.csv` | Etiquetas oficiales de febrero y marzo de 2017 | Contraste y prueba final |
| `sample_submission_v2.csv` | Suscriptores de prueba (caducidades de abril de 2017) | Envío a la competición |

Columnas de transacciones: método de pago, días del plan, precio de lista, importe
pagado, renovación automática, fecha de transacción, fecha de caducidad y cancelación.
Columnas de registros de uso: fecha, canciones escuchadas por tramo de duración (menos
del 25 %, 25-50 %, 50-75 %, 75-98,5 % y más del 98,5 %), canciones únicas y segundos
totales. T08 y T42 miden rangos y valores reales y corrigen este documento si no
coinciden.

Por qué los registros de uso estaban fuera en la versión 1 y ahora no: el motivo era
solo el tamaño. Agregados por mes con DuckDB caben en un portátil, y son la única forma
de separar la baja comercial de la inactividad.

Qué meses se pueden etiquetar: con transacciones hasta el 31-03-2017, una caducidad solo
se resuelve si caducidad + horizonte cae antes de esa fecha. Con 30 días, hasta febrero
de 2017; con 180 días, hasta septiembre de 2016. Las de marzo usan `train_v2` como
prueba final; las de abril son la prueba de la competición.

Limitaciones conocidas o esperadas, a medir en T09 y T42:
- `bd` tiene valores imposibles; el género falta en buena parte de los socios.
- Transacciones duplicadas y cancelaciones que cambian la caducidad.
- Segundos de escucha negativos o enormes en algunos registros.
- La etiqueta derivada no coincidirá al 100 % con la oficial: un trabajo reciente la
  reconstruye con un 92,1 % de concordancia con `train_v2` (arXiv 2607.00473).

## Riesgos

Resumen; el análisis completo sigue la guía de Gabriel basada en la escala de gravedad
del MIT AI Incident Tracker (T29). Gravedades propuestas, sin contrastar todavía con los
umbrales oficiales vigentes.

| Riesgo | Categoría MIT | Gravedad propuesta | Mitigación |
|---|---|---|---|
| Fuga temporal: métricas que no se repiten el mes siguiente | Pérdidas económicas; epistémico | Sustancial | Puerta única de eventos, perturbación y canario, ventana deslizante |
| Etiqueta derivada mal construida o horizonte mal elegido | Epistémico | Sustancial | Contraste con etiquetas oficiales; horizonte decidido por una persona con el informe de regreso |
| Leer el efecto observado del descuento como causal sin serlo | Pérdidas económicas; epistémico | Sustancial | Sensibilidad, solapamiento, uso solo como prior del experimento |
| Perfiles nuevos con incertidumbre infravalorada | Pérdidas económicas; epistémico | Menor a sustancial | Error de cuantización como alarma; cobertura en celdas apartadas |
| Política que saca provecho de inactivos que olvidan que pagan | Pérdidas económicas (del usuario); derechos de consumidores | Sustancial (sin determinar) | Fuera de alcance por escrito; revisión ética en T43; ninguna acción oculta información |
| La edad o el género influyen en quién recibe acciones extra | Trato diferencial | Menor a sustancial (sin determinar) | `bd` y `gender` fuera del modelo y del SOM; proporción de acciones por grupo |
| Decidir con efectos simulados como si fueran reales | Pérdidas económicas; epistémico | Sustancial | Marca SIMULADO; bloqueo hasta el experimento real |
| Uso de datos de la competición fuera de sus reglas | Privacidad (y riesgo de ejecución) | Sin determinar | No redistribuir datos; revisar reglas antes de publicar (T37) |

Riesgos de ejecución (no son categorías del MIT): volumen de los registros de uso,
cambios de esquema entre versiones de los ficheros, coste de cálculo del modelo
bayesiano, y que Kaggle no admita envíos fuera de plazo.

## Métricas de éxito

| Métrica | Umbral | Dónde se comprueba |
|---|---|---|
| Concordancia de la etiqueta derivada con `train_v2` | ≥ 0,90 [provisional] | `reports/labels.json` |
| Variables que cambian al perturbar eventos posteriores al corte (incluidas actividad y SOM) | 0 | `reports/leakage.json` |
| Canario de fuga detectado | Sí | `reports/leakage.json` |
| Horizontes comparados en el informe de regreso | ≥ 4 | `reports/horizon.json` |
| Mejora de log loss frente a la tasa histórica por plan | ≥ 20 % [provisional] | `reports/metrics.json` |
| Mejora de log loss al añadir actividad, en el mismo backtest | Se informa, sin umbral | `reports/metrics.json` |
| Desviación de la ROC-AUC entre meses de prueba | ≤ 0,03 [provisional] | `reports/metrics.json` |
| Diferencia máxima de calibración por decil | ≤ 0,05 [provisional] | `reports/metrics.json` |
| Índice de concordancia de la supervivencia | ≥ 0,70 [provisional] | `reports/survival.json` |
| Conservación de la topología del SOM (Spearman entre distancias del mapa y de prototipos) | ≥ 0,5 [provisional] | `reports/som.json` |
| Recuperación del efecto plantado en datos sintéticos (dentro del intervalo del 90 %) | Sí | tests |
| Cobertura del intervalo del 90 % en celdas del SOM apartadas | ≥ 0,80 [provisional] | `reports/unseen_profiles.json` |
| Ahorro frente a la mejor política trivial a 6 meses | > 0 € | `reports/metrics.json` |
| Atributos sensibles en el modelo y en el SOM | 0 | `reports/compliance.json` |
| Latencia p95 de `/predict` | ≤ 200 ms | `reports/perf.json` |

Supuestos económicos [supuesto]: margen del 50 % sobre el importe pagado; coste del
descuento, lo que se deja de cobrar; atención prioritaria, 0,5 €; contacto de cuidado,
3 €. El valor del cliente usa el importe pagado y la duración del plan de su última
transacción.
