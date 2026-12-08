# Cumplimiento: AI Act, RGPD y reglas de uso de los datos (T28)

> Versión 1, 7 de diciembre de 2026. Análisis de trabajo, no asesoramiento jurídico. Lo
> revisa y aprueba Gabriel; antes de cualquier uso real con clientes debería verlo el
> delegado de protección de datos de quien lo despliegue.

## Dos situaciones distintas

| Situación | Qué es | Quién responde |
|---|---|---|
| **A. Este proyecto** | Investigación académica y docencia con los datos de la WSDM Cup 2018, en el PC de Gabriel y en repositorios propios | Gabriel, como investigador que trata los datos según las reglas de la competición |
| **B. Despliegue hipotético** | El sistema que describe el brief, usado por un servicio de suscripción en la UE con sus propios clientes | La empresa que lo despliega (responsable del tratamiento y responsable del despliegue según el AI Act) |

Este documento cubre A con detalle y deja escrito qué cambiaría en B, porque la plantilla
`ml_panel_temporal` está pensada para reutilizarse.

## Reglas de uso de los datos

Reglas de la competición, leídas el 7 de diciembre de 2026 en la página de Kaggle (sección 7):

- **Uso permitido:** solo para la competición, los foros de Kaggle, la investigación
  académica y la educación.
- **Seguridad:** medidas razonables para que nadie que no haya aceptado las reglas acceda a
  los datos. Prohibido transmitirlos, duplicarlos, publicarlos o redistribuirlos.
- **Sin licencia:** participar no da licencia ni propiedad sobre los datos.
- **Código:** se puede publicar el desarrollado con los datos (sección 8.B), y se considera
  licenciado con una licencia de código abierto.
- **Envíos fuera de plazo:** la competición los admite (botón "Late Submission").

Qué permite y qué no en este proyecto:

| Uso | Decisión |
|---|---|
| Entrenar y evaluar modelos en el PC de Gabriel | Sí |
| Resultados agregados en artículos, tesis y clases | Sí (investigación y educación) |
| Código en GitHub; notebook público en Kaggle | Sí, sin filas de datos fuera de Kaggle |
| Datos o muestras en repositorios, paquetes, fixtures o informes | No |
| Gemelo sintético (T51) | Por defecto, con parámetros elegidos a mano; con parámetros de KKBox, solo agregados que publique el artículo y con la cita (T37, B23) |
| Uso comercial del modelo entrenado con estos datos | No: queda fuera de los usos permitidos |

## Clasificación de riesgo

### Prácticas prohibidas (artículo 5)

El sistema no es una práctica prohibida, pero hay un punto que vigilar. El artículo 5
prohíbe las técnicas que distorsionan el comportamiento de forma manipuladora y las que
explotan vulnerabilidades. Una política que buscara que los **inactivos que pagan** sigan
pagando sin darse cuenta se acercaría a esa línea, además de ser una práctica desleal con el
consumidor. Por eso:

- el documento funcional deja esa política fuera de alcance por escrito;
- ninguna acción oculta información ni se aprovecha de la falta de uso;
- T43 incluye la revisión ética de lo que se hace con ese grupo.

### Alto riesgo (artículo 6 y anexo III)

**No es de alto riesgo.** La predicción de bajas y la asignación de ofertas de retención en
un servicio de música no aparecen en el anexo III. Ese anexo sí incluye, por ejemplo, la
solvencia crediticia y la fijación de precios de seguros de vida y salud.

**Si la plantilla se reutiliza en uno de esos ámbitos, la clasificación cambia** y hay que
repetir este análisis. Con el Digital Omnibus, las obligaciones de los sistemas de alto
riesgo del anexo III se aplican desde el 2 de diciembre de 2027.

### Transparencia (artículo 50) y alfabetización (artículo 4)

- El artículo 50 se aplica si el sistema interactúa con personas o genera contenido. Aquí
  solo hay asistentes internos que consultan la herramienta MCP (T24), así que las
  obligaciones son internas (ver "Transparencia").
- El artículo 4 pide que quien use el sistema tenga una formación suficiente en IA. En la
  situación B, el equipo de retención necesita entender qué es un riesgo, qué es un efecto
  observacional y qué significa "SIMULADO".

**Conclusión:** riesgo mínimo, con obligaciones de transparencia internas y la vigilancia
del artículo 5 sobre los inactivos.

## Base legal

### Situación A: investigación

- **Datos personales seudonimizados.** `msno` está seudonimizado, pero la historia de pagos
  y de uso sigue refiriéndose a personas concretas. Se tratan como datos personales
  seudonimizados, no como anónimos.
- **Aplicabilidad del RGPD.** Los titulares son clientes de KKBOX, fuera de la UE, pero el
  tratamiento lo hace en España un investigador establecido en la UE. Por prudencia se
  aplica el RGPD (artículo 3.1).
- **Base:** interés legítimo en la investigación científica (artículo 6.1.f), con las
  garantías del artículo 89: seudonimización, minimización (agregados mensuales), ningún
  intento de reidentificación y conservación limitada a la duración de la investigación.
- **Origen de los datos:** KKBOX, el responsable original, los cedió para la competición
  bajo sus reglas. El uso de este proyecto no sale de esas reglas.

### Situación B: despliegue hipotético

| Tema | Qué haría falta |
|---|---|
| Base para predecir la baja | Interés legítimo, con su evaluación documentada, o ejecución del contrato si se limita a gestionar la suscripción |
| Ofertas de retención | Son mercadotecnia directa: el cliente tiene derecho absoluto a oponerse (artículo 21.2) y la oposición se respeta en la política |
| Decisiones automatizadas (artículo 22) | Ofrecer o no un descuento no suele producir efectos jurídicos ni significativos parecidos. Aun así, la política la aprueba una persona y el cliente puede pedir explicación |
| Evaluación de impacto (artículo 35) | Probable: es elaboración de perfiles a gran escala con datos de comportamiento, y la lista de la AEPD lo recoge |
| Información al cliente (artículos 13 y 14) | La política de privacidad debe decir que se elaboran perfiles de riesgo de baja y con qué fin |

## Datos sensibles

El detalle está en `docs/03-modelo-de-datos.md` (T06). En resumen:

- **Sin categorías especiales del artículo 9.** No hay datos de salud, origen, ideología ni
  orientación, y no se infieren.
- **Edad y género:** no son categorías especiales, pero sí causa de trato diferencial. Se
  quedan fuera del modelo, del SOM y de las reglas de acción. T27 comprueba que no están en
  el modelo guardado y T29 mide la proporción de acciones por grupo.
- **`city`:** puede actuar como sustituto. T29 lo mide.
- **Comportamiento de escucha:** solo agregados mensuales.
- **Fuera de Git:** ningún dato ni muestra.

## Supervisión humana

Ninguna decisión sobre un cliente se toma sin una regla que haya aprobado una persona.

| Punto de control | Quién decide | Dónde queda |
|---|---|---|
| Umbrales provisionales y documento funcional | Gabriel | T01, `approvals.yaml` |
| Horizonte de la baja para negocio | Una persona, con el informe de regreso | T44 |
| Regla de decisión (umbral de coste de Chow) y costes | El responsable de retención | Configuración, aprobada antes de usarla |
| Qué hacer con los inactivos que pagan | Revisión ética | T43 |
| Efectos simulados | Bloqueados: no se usan para decidir hasta que haya un experimento real | Marca SIMULADO |
| Perfiles poco conocidos | La predicción va con intervalo ampliado y aviso; la acción por defecto es no hacer nada | T48 |
| Publicación en Kaggle | Gabriel, con su CLI | T38, T39 |

En la situación B, además:
- un interruptor para parar la política sin desplegar código;
- seguimiento mensual de la deriva y de la proporción de acciones por grupo;
- revisión trimestral de la regla.

## Transparencia

- **Hacia quien decide.** Cada recomendación lleva el riesgo con su intervalo, el valor, la
  acción, la probabilidad de que compense y las razones principales. El efecto del
  descuento se presenta como **observacional**, con su análisis de sensibilidad, nunca como
  causal.
- **Hacia los asistentes internos.** La herramienta MCP devuelve el mismo contrato que la
  API y marca los perfiles poco conocidos y los efectos simulados.
- **Hacia la comunidad.** Código público, ficha del modelo con sus limitaciones (etiqueta
  derivada, fuga controlada, solapamiento del descuento), métricas en el corte honesto y
  cuánto las infla el planteamiento oficial (T13).
- **Hacia el cliente (situación B).** Aviso de privacidad sobre los perfiles de riesgo,
  derecho de oposición a las ofertas y vía para pedir explicación.
