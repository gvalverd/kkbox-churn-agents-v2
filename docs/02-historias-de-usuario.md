# Historias de usuario

> Generadas por el agente de producto (nivel frontier) desde el documento funcional.
> Validación: secciones obligatorias, juez LLM con la rúbrica INVEST
> (`config/rubrics/historias_invest.yaml`) y aprobación humana.
> La versión estructurada, con las tareas, está en `../backlog.yaml`.

## HU-00 Definición del proyecto (3 puntos)

Como responsable de negocio, quiero un proyecto definido y aprobado, con los umbrales fijados antes de ver los datos, para que el equipo trabaje sobre lo acordado y nadie mueva la meta después.

- Dado el brief, cuando el agente de producto genera el documento funcional, entonces tiene todas las secciones obligatorias y los umbrales marcados como provisionales.
- Dado el documento funcional, cuando una persona lo revisa, entonces su aprobación queda registrada en approvals.yaml antes de empezar la ingesta.

Tareas: T01, T02, T03, T04.

## HU-01 Datos con fechas fiables (5 puntos)

Como analista de retención, quiero socios y transacciones cargados con contrato y rangos de fechas comprobados, para que pueda confiar en la historia de cada suscriptor.

- Dados members_v3, transactions y transactions_v2, cuando se ejecuta la ingesta, entonces se cargan los tres en Parquet con su contrato de columnas y el informe da filas, duplicados y fecha mínima y máxima de cada uno.
- Dadas transacciones duplicadas exactas, cuando se limpia, entonces no queda ninguna y el informe dice cuántas se quitaron.
- Dada una edad fuera de 1 a 100, cuando se limpia, entonces se marca como desconocida y no se usa en el modelo.

Tareas: T05, T06, T08, T09.

## HU-02 Etiqueta de no renovación contrastada (5 puntos)

Como científico de datos, quiero la etiqueta de baja derivada de las transacciones con la regla oficial de 30 días, para que tenga etiquetas para todos los meses y no solo para los dos que da la competición.

- Dado un suscriptor que caduca el día d, cuando no hay transacción que renueve entre d y d+30, entonces la etiqueta es baja; y cuando la hay, es renovación.
- Dadas las etiquetas oficiales de train_v2, cuando se comparan con las derivadas, entonces la concordancia es al menos 0,90 y el informe clasifica los desacuerdos por causa.

Tareas: T10.

## HU-03 Panel por cortes sin fuga temporal (8 puntos)

Como responsable del equipo de datos, quiero un panel mensual cuyas variables solo usen lo ocurrido antes de cada corte, para que la métrica que vea hoy sea la que obtenga el mes que viene.

- Dado un corte c, cuando se construye el panel, entonces entran solo los suscriptores cuya última caducidad conocida en c cae en el mes que empieza en c, y todas sus variables usan eventos con fecha anterior a c.
- Dados los eventos posteriores a cada corte, cuando se alteran o se borran al azar, entonces ninguna variable del panel cambia.
- Dada una variable canario construida con la fecha de renovación, cuando se pasa el control de fuga, entonces se detecta y el control falla.
- Dada la configuración oficial de la competición, cuando se compara con el corte honesto, entonces el informe da la diferencia de métrica entre ambas.

Tareas: T07, T11, T12, T13.

## HU-04 Riesgo validado en el tiempo (8 puntos)

Como responsable de retención, quiero una probabilidad de no renovar validada en meses que el modelo no ha visto, para que pueda planificar con números que se mantienen.

- Dado un mes de prueba, cuando se entrena, entonces solo se usan filas cuya etiqueta estaba resuelta antes del corte de ese mes.
- Dada la ventana de entrenamiento, cuando se ajustan hiperparámetros, entonces ningún suscriptor está a la vez en una partición de ajuste y en la de comprobación.
- Dados los meses de prueba, cuando se compara con la tasa histórica por plan, entonces el log loss mejora al menos un 20 % y la ROC-AUC varía como mucho 0,03 entre meses.
- Dados los deciles de probabilidad de cada mes de prueba, cuando se comparan con la tasa real, entonces la diferencia máxima no supera 0,05.

Tareas: T14, T15, T17.

## HU-05 Supervivencia como comparación (5 puntos)

Como científico de datos, quiero un modelo de tiempo hasta la baja evaluado en la misma partición temporal, para que sepa si modelar el ciclo de renovación aporta frente al clasificador.

- Dados los mismos meses de prueba que el clasificador, cuando se evalúa el modelo de supervivencia, entonces el informe da índice de concordancia, Brier a 30 días y la comparación con el clasificador.
- Dado un suscriptor sin renovación observada al final de los datos, cuando se construye el conjunto de supervivencia, entonces se trata como censurado y no como baja.

Tareas: T18.

## HU-06 Acción y momento por suscriptor (8 puntos)

Como responsable de retención, quiero qué acción tomar con cada suscriptor que caduca, si alguna, según su valor y el efecto esperado, para que no gaste en quien renueva igual ni en quien se va igual, ni despierte a quien renueva solo.

- Dados el valor de cada suscriptor y los efectos del experimento simulado, cuando se elige la acción, entonces la política da más valor que no hacer nada, que actuar con todos y que actuar con los de más riesgo.
- Dados los suscriptores con renovación automática, cuando se aplica la política, entonces no se les contacta salvo que el efecto estimado compense el coste.
- Dada cualquier política, cuando se aplica, entonces nadie recibe un precio distinto ni menos que el servicio estándar.
- Dados los resultados simulados, cuando se muestran en informes o notebook, entonces llevan la marca SIMULADO.

Tareas: T16, T19, T20, T21, T22.

## HU-07 Servicio para CRM y asistentes (3 puntos)

Como equipo de CRM, quiero una API y una herramienta MCP que devuelvan riesgo, valor y acción, para que podamos integrarlo en sistemas y asistentes.

- Dado un suscriptor válido, cuando se llama a /predict, entonces se devuelve una probabilidad entre 0 y 1, el valor esperado y la acción.
- Dado un campo desconocido o un valor fuera de contrato, cuando se llama a /predict, entonces se responde 422 sin puntuar.

Tareas: T23, T24, T25, T26.

## HU-08 Cumplimiento y operación (3 puntos)

Como delegado de protección de datos, quiero que el modelo no use edad ni género y que los riesgos estén analizados, para que se cumplan RGPD, AI Act y las reglas de uso de los datos.

- Dado el modelo guardado, cuando se inspeccionan sus variables, entonces no incluye bd, gender, msno ni la etiqueta.
- Dado el repositorio, cuando se ejecuta la CI, entonces pasan ruff con reglas de seguridad, los tests y la comprobación de config, y no hay datos ni secretos.

Tareas: T27, T28, T29, T30, T31, T32, T33, T34.

## HU-09 Publicación en Kaggle (5 puntos)

Como autor del caso, quiero un envío fuera de plazo y un notebook centrado en fuga temporal, validación y decisión, para que la comunidad vea qué cambia cuando los datos tienen fechas.

- Dado el conjunto de prueba de abril de 2017, cuando se genera el envío, entonces tiene una fila por suscriptor de sample_submission_v2 y probabilidades entre 0 y 1.
- Dado el notebook generado, cuando se ejecuta de principio a fin, entonces no hay errores y sus métricas coinciden con reports/metrics.json con diferencia máxima 0,001.
- Dado el metadata, cuando se sube a Kaggle, entonces el notebook es privado hasta que una persona apruebe hacerlo público.

Tareas: T35, T36, T37, T38, T39.

## HU-10 Plantilla reutilizable (3 puntos)

Como autor del framework, quiero la plantilla ml_panel_temporal extraída de este proyecto cuando funcione, para que el siguiente caso con fechas empiece desde ella y no desde cero.

- Dado el proyecto con los tests en verde, cuando se extrae la plantilla y se genera un proyecto nuevo desde ella, entonces sus tests pasan con datos sintéticos.
- Dada la plantilla, cuando se propone a agentic-dev-team, entonces hay un pull request con la aprobación de una persona.

Tareas: T40, T41.
