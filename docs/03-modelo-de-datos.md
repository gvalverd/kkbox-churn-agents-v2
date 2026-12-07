# Modelo de datos y diccionario (T06)

> Versión 1, 7 de diciembre de 2026. Se escribe antes de la ingesta, con la descripción de
> la competición y el documento funcional. T08 (transacciones y socios) y T42 (registros de
> uso) miden los rangos y valores reales y corrigen este documento donde no coincidan; cada
> corrección queda en Git. Los valores marcados *(a medir)* son hipótesis.

## Entidades

| Entidad | Clave | Fichero(s) | Fecha que decide el corte | Granularidad |
|---|---|---|---|---|
| Socio | `msno` | `members_v3.csv` | `registration_init_time` | Una fila por socio |
| Transacción | `msno` + `transaction_date` (+ orden de lectura) | `transactions.csv`, `transactions_v2.csv` | `transaction_date` | Una fila por pago, renovación o cancelación |
| Registro de uso | `msno` + `date` | `user_logs.csv`, `user_logs_v2.csv` | `date` | Una fila por socio y día con actividad |
| Etiqueta oficial | `msno` | `train.csv` (febrero de 2017), `train_v2.csv` (marzo de 2017) | Mes de caducidad | Una fila por socio que caduca en ese mes |
| Socio de prueba | `msno` | `sample_submission_v2.csv` | Caducidades de abril de 2017 | Una fila por socio |

Entidades derivadas, que no existen en los ficheros y se construyen en tareas posteriores:

| Entidad derivada | Clave | Se construye en | Qué es |
|---|---|---|---|
| Ciclo | `msno` + transacción que lo abre | T10 | Periodo pagado, desde la transacción hasta `membership_expire_date`, con las cancelaciones aplicadas |
| Caducidad | `msno` + fecha de caducidad | T10 | Fin de un ciclo; de ahí sale la etiqueta (baja si no hay renovación en 30 días) |
| Actividad mensual | `msno` + mes | T42 | Agregado de los registros de uso por socio y mes con DuckDB |
| Fila del panel | `msno` + corte | T12 | Socio cuya última caducidad conocida cae en el mes del corte, con variables anteriores al corte |

### Relaciones

- Un socio tiene cero o más transacciones, cero o más días de uso y, como mucho, una
  etiqueta oficial por mes. Puede haber transacciones y uso de socios que no están en
  `members_v3.csv`. T09 cuenta cuántos, y esas filas se conservan sin variables de alta.
- Una transacción abre o modifica un ciclo. Una cancelación (`is_cancel = 1`) puede
  adelantar la caducidad del ciclo vigente.
- El panel solo une tablas por `msno` y solo con eventos de fecha **anterior** al corte.

### Claves temporales y la puerta única

Cada tabla tiene **una** columna de fecha que decide si un evento es anterior al corte
(`docs/project.kkbox.yaml`, campo `date`). Toda lectura de eventos para construir
variables pasa por una única función, `events_before(tabla, cutoff)`, que filtra por esa
columna con `fecha < cutoff`. No hay otra forma de leer eventos.

| Tabla | Columna de corte | Formato | Rango esperado |
|---|---|---|---|
| Socios | `registration_init_time` | `AAAAMMDD` | 2004-2017 *(a medir)* |
| Transacciones | `transaction_date` | `AAAAMMDD` | 2015-01-01 a 2017-03-31 |
| Registros de uso | `date` | `AAAAMMDD` | 2015-01-01 a 2017-03-31 |

Casos que la puerta no resuelve sola y que T13 comprueba:

- **`membership_expire_date` es una fecha futura dentro de una transacción pasada.** Saber
  cuándo caduca el ciclo vigente es legítimo, porque se conoce al pagar. Lo que no se puede
  usar es si hubo renovación después del corte. Las variables solo usan la caducidad del
  último ciclo pagado antes del corte.
- **Cancelaciones posteriores al corte que cambian una caducidad anterior.** No se aplican
  al construir variables; solo cuentan para la etiqueta.
- **Variables de alta.** `city`, `registered_via` y `registration_init_time` son de
  `members_v3`, que es una foto de 2017. Si un valor pudiera haber cambiado después del
  corte, eso es fuga. Se asume que son estables y T13 lo deja anotado como supuesto.

## Diccionario

### Socios (`members_v3.csv`)

| Columna | Tipo | Significado | Dominio esperado | Uso en el modelo |
|---|---|---|---|---|
| `msno` | texto | Identificador seudonimizado del socio | Cadena opaca, única | Solo para unir; **nunca** como variable |
| `city` | entero | Ciudad, codificada | Códigos 1-22 *(a medir)* | Variable categórica |
| `bd` | entero | Edad declarada | Muchos 0 y valores imposibles; válido 1-100 | **No entra** en el modelo ni en el SOM; solo para medir trato diferencial |
| `gender` | texto | Género declarado | `male`, `female`, vacío (falta en buena parte) | **No entra**; solo para medir trato diferencial |
| `registered_via` | entero | Canal de alta, codificado | Pocos códigos *(a medir)* | Variable categórica |
| `registration_init_time` | fecha | Fecha de alta | `AAAAMMDD` | Antigüedad al corte |

### Transacciones (`transactions.csv`, `transactions_v2.csv`)

| Columna | Tipo | Significado | Dominio esperado | Uso |
|---|---|---|---|---|
| `msno` | texto | Socio | — | Unión |
| `payment_method_id` | entero | Método de pago, codificado | Unas 40 categorías *(a medir)* | Variable |
| `payment_plan_days` | entero | Días del plan | 30 la mayoría; también 0, 7, 90, 180, 410 *(a medir)* | Variable; tipo de plan para el control del descuento |
| `plan_list_price` | entero | Precio de lista | En la moneda del servicio; hay ceros *(a medir)* | Valor; tratamiento del descuento |
| `actual_amount_paid` | entero | Importe pagado | Puede ser menor que el de lista o cero | Valor; tratamiento del descuento |
| `is_auto_renew` | 0/1 | Renovación automática activa | 0, 1 | Variable; política por defecto |
| `transaction_date` | fecha | Fecha de la transacción | `AAAAMMDD` | **Columna de corte** |
| `membership_expire_date` | fecha | Caducidad del ciclo tras la transacción | `AAAAMMDD`, a veces anterior a la transacción *(a medir)* | Ciclos, etiqueta y población del panel |
| `is_cancel` | 0/1 | La transacción cancela la suscripción | 0, 1 | Ciclos y etiqueta |

`transactions_v2.csv` amplía hasta el 31-03-2017 y se solapa con `transactions.csv`. T08
une los dos ficheros y T09 elimina los duplicados exactos y cuenta los que no lo son.

**Descuento (RF-17):** el ciclo vigente tiene descuento si, en la transacción que lo abrió,
`actual_amount_paid < plan_list_price`. Nunca se usa la transacción de renovación, que es
posterior al corte.

### Registros de uso (`user_logs.csv`, `user_logs_v2.csv`)

| Columna | Tipo | Significado | Dominio esperado | Uso |
|---|---|---|---|---|
| `msno` | texto | Socio | — | Unión |
| `date` | fecha | Día | `AAAAMMDD` | **Columna de corte** |
| `num_25` | entero | Canciones escuchadas menos del 25 % | ≥ 0 | Agregado mensual |
| `num_50` | entero | Escuchadas entre el 25 % y el 50 % | ≥ 0 | Agregado mensual |
| `num_75` | entero | Entre el 50 % y el 75 % | ≥ 0 | Agregado mensual |
| `num_985` | entero | Entre el 75 % y el 98,5 % | ≥ 0 | Agregado mensual |
| `num_100` | entero | Más del 98,5 % | ≥ 0 | Agregado mensual |
| `num_unq` | entero | Canciones únicas | ≥ 0 | Agregado mensual |
| `total_secs` | real | Segundos totales | Hay negativos y valores enormes; se recorta a [0, 86.400] y se cuenta cuántos | Agregado mensual |

Unos 30 GB en total. Se convierten una vez a Parquet con DuckDB (T42) y el panel solo ve
agregados por socio y mes: días activos, canciones por tramo, únicas, segundos, y días
desde el último uso antes del corte.

**Inactivo que paga (RF-14, T43):** suscripción vigente en el corte y 0 días activos en los
30 días anteriores. Definición fijada antes de mirar la baja.

### Etiquetas oficiales y prueba

| Fichero | Columnas | Uso |
|---|---|---|
| `train.csv` | `msno`, `is_churn` | Etiquetas de febrero de 2017: contraste de la etiqueta derivada (T10) |
| `train_v2.csv` | `msno`, `is_churn` | Etiquetas de marzo de 2017: prueba final y contraste; no se usan para elegir nada |
| `sample_submission_v2.csv` | `msno`, `is_churn` | Socios que caducan en abril de 2017, para el envío a la competición |

**Etiqueta derivada (T10):** baja = no hay transacción que renueve en los 30 días
siguientes a la caducidad. Con transacciones hasta el 31-03-2017, una caducidad solo se
resuelve si caducidad + 30 días ≤ 31-03-2017. La regla no se cambia para mejorar la
métrica; cualquier cambio va a un ADR.

### Calidad que T09 y T42 miden y publican

- Duplicados exactos y casi exactos entre `transactions` y `transactions_v2`.
- `bd` fuera de [1, 100] y `gender` vacío: proporción.
- `membership_expire_date` anterior a `transaction_date`.
- `total_secs` negativos o mayores que un día.
- Socios con transacciones o uso que no están en `members_v3`.
- Concordancia de la etiqueta derivada con `train` y `train_v2`.

## Datos sensibles

**Qué hay:**
- **Identificador:** `msno` está seudonimizado por KKBOX. Que no se pueda saber quién es la
  persona no lo convierte en dato anónimo: con la historia de pagos y de uso, una fila
  sigue refiriéndose a una persona concreta.
- **Atributos personales:** edad (`bd`) y género (`gender`). Se registran solo para medir
  trato diferencial y **nunca** entran en el modelo, en el SOM ni en las reglas de acción
  (`sensitive_features` y `never_features` de `project.kkbox.yaml`). T27 comprueba que
  `bd`, `gender` y `msno` no están en el modelo guardado.
- **Comportamiento:** los hábitos de escucha y de pago son datos personales de
  comportamiento. Solo se usan agregados por mes.
- **Ubicación:** `city` es una ubicación gruesa y codificada. Se usa como variable, y T29 mide
  si actúa como sustituto de un atributo sensible, junto con la proporción de acciones por
  grupo de edad y género.

**Reglas de tratamiento:**

1. **Los datos no entran en Git.** `data/` y `project/data/` están en `.gitignore`.
   Tampoco entran en notebooks con salidas, informes, fixtures ni capturas. Las pruebas
   usan datos sintéticos.
2. **Los informes solo llevan agregados.** Ninguna tabla de un informe identifica a un
   socio ni lista `msno`.
3. **No se intenta reidentificar** a nadie ni se cruzan los datos con otras fuentes
   externas.
4. **Uso según las reglas de la competición** (sección 7): competición, foros de Kaggle,
   investigación académica y educación; sin redistribución. El detalle está en
   `docs/04-cumplimiento.md` (T28) y en `kaggle/README.md` (T37).
5. **El gemelo sintético (T51)** solo contiene parámetros agregados, nunca filas ni
   identificadores reales, y pasa los controles de privacidad de su tarea.
6. **Inactivos que pagan:** ninguna acción oculta información ni se aprovecha de que el
   socio no use el servicio. Revisión ética en T43.
