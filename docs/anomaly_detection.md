# Manufacturing anomaly detection

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Problem Description](#en-1) | [Descripción del problema](#es-1) |
| 2 | [Algorithm Selection](#en-2) | [Selección del algoritmo](#es-2) |
| 3 | [Isolation Forest Explanation](#en-3) | [Funcionamiento de Isolation Forest](#es-3) |
| 4 | [Feature Selection](#en-4) | [Selección de variables](#es-4) |
| 5 | [Data Preparation](#en-5) | [Preparación de datos](#es-5) |
| 6 | [Model Configuration](#en-6) | [Configuración del modelo](#es-6) |
| 7 | [Detection Results](#en-7) | [Resultados de detección](#es-7) |
| 8 | [Validation Strategy](#en-8) | [Estrategia de validación](#es-8) |
| 9 | [Assumptions and Limitations](#en-9) | [Supuestos y limitaciones](#es-9) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Manufacturing anomaly detection**

<a id="en-1"></a>

## Problem Description

Identify unusual combinations of cycle time and temperature for operator
review. Records with defects are rows with `Defect Count > 0`. Data quality
issues describe unreliable or incomplete input. Statistical anomalies are
eligible observations isolated by the model. These categories can overlap.
An alert alone cannot establish a failure or its cause.

<a id="en-2"></a>

## Algorithm Selection

Isolation Forest can explore numeric measurements without labeled breakdowns.
It models combinations of readings without specifying a physical limit or a
target alert rate. This makes it useful for prioritizing investigation when
failure labels and sensor tolerances are unavailable.

We compared one pooled forest and separate forests using the same 2,371
eligible rows, two features and seed. The pooled forest flagged 114 of 289
events on MC-001 (39.45%) and 106 of 300 on MC-008 (35.33%), versus 31 of 297
on MC-005 (10.44%). Median cycle time spans 51.83 on MC-001 to 68.925 on
MC-008. Median temperature spans 38.36 to 51.37. The pooled model can isolate
machines at the edges of this range for ordinary operating conditions.
We selected separate forests to evaluate each event against its own machine.
The comparison is descriptive and cannot establish which flags are correct.

<a id="en-3"></a>

## Isolation Forest Explanation

Each tree repeatedly selects a feature and a random split. Observations that
require relatively few splits to isolate tend to be unusual. The forest
combines isolation depths across trees. Scikit-learn's `decision_function`
returns a signed margin relative to the decision threshold. A negative score
corresponds to prediction −1. A nonnegative score corresponds to prediction 1.
More negative values indicate stronger isolation within that model. Scores
are neither failure probabilities nor calibrated across machines.

<a id="en-4"></a>

## Feature Selection

| Field | Use and evidence |
|---|---|
| Cycle Time, Temperature | Continuous inputs in their original units. Random tree splits do not require standardization. |
| Defect Count | Retain on flagged events for interpretation. The eligible mean is 0.0304 for Completed and 1.8922 for Rejected. Using this sparse outcome could make the detector primarily identify known defects. |
| Machine ID | Partition training and scoring by machine. The identifier has no numeric ordering. |
| Product ID | Context only. Across five products, eligible cycle medians range from 59.89 to 61.12 and temperature medians from 44.385 to 45.25. Small pooled differences do not rule out interactions within a machine. Further splitting would reduce sample sizes. |
| Production Status | Separate downtime. Eligible Completed and Rejected medians are 60.78 and 59.27 for cycles, 44.975 and 44.09 for temperature. Both represent production attempts. |
| Timestamp | Retain in the source for investigation. The short window gives limited evidence of seasonality. Using raw time could isolate the beginning and end of the file. |

<a id="en-5"></a>

## Data Preparation

The batch reuses the typed DataFrame and its one-based source row index.
No values are imputed or clipped. The following rules apply in order and
assign each excluded row its first applicable reason.

| Reason | Sample rows | Rule |
|---|---:|---|
| quality_error | 11 | Exclude critical validation failures, including negative defect counts, and missing machine IDs. |
| duplicate | 1 | Keep the first observation and exclude later exact copies from fitting and scoring only. |
| non_production | 115 | Exclude downtime. Its 114 zeros and one missing cycle are unsuitable for this production baseline. |
| missing_or_invalid_measurement | 2 | Require finite values in both features and positive cycle duration. The remaining two exclusions are missing temperatures. |
| insufficient_history | 0 | Exclude entire machines with fewer than 256 eligible rows. |

Statistical warnings alone do not invalidate a reading. Both values of 145
remain available for review. Excluded rows have no score or normal label.
The five production metrics retain their separate field eligibility rules.

<a id="en-6"></a>

## Model Configuration

| Parameter | Value | Rationale |
|---|---|---|
| n_estimators | 100 | Initial ensemble size balancing random split variation and batch cost. |
| max_samples | 256 | Fixed observations per tree across machines. The same minimum ensures every fitted machine supports that sample size. |
| contamination | auto | Use the estimator's automatic decision threshold without imposing a quota. |
| random_state | 42 | Reproduce splits for the same input order and software environment. |

The 256-row minimum is an engineering choice, not a statistical guarantee.
All eight machines have 289–304 eligible observations. Small batches may
have no eligible machines. Fitting happens once per eligible machine on each
batch run. No serialized model is required by the HTTP service.

<a id="en-7"></a>

## Detection Results

Run `python -m src.main` to refresh `output/results.json`. The supplied CSV
with scikit-learn 1.10.0 produced 2,371 evaluations, 129 exclusions, 1,938
normal predictions and 433 statistical flags. The rate is
`100 × 433 / 2371 = 18.26233656684943%`. It is null when no rows are scored.
Of the 433 flags, 44 have positive defect counts.

| Machine | Evaluated | Flagged | Normal |
|---|---:|---:|---:|
| MC-001 | 289 | 41 | 248 |
| MC-002 | 300 | 77 | 223 |
| MC-003 | 292 | 37 | 255 |
| MC-004 | 292 | 52 | 240 |
| MC-005 | 297 | 49 | 248 |
| MC-006 | 297 | 57 | 240 |
| MC-007 | 304 | 66 | 238 |
| MC-008 | 300 | 54 | 246 |

Example flags from the original file, with display scores rounded to six decimals:

| Source row | Machine | Cycle | Temperature | Defects | Status | Score |
|---|---|---:|---:|---:|---|---:|
| 1889 | MC-001 | 59.26 | 145.0 | 1 | Completed | −0.344385 |
| 667 | MC-003 | 49.08 | 145.0 | 0 | Completed | −0.336840 |
| 864 | MC-008 | 57.18 | 60.54 | 0 | Completed | −0.212770 |

Use `GET /api/v1/anomalies` or the `anomaly_detection` field of
`GET /api/v1/results`. Plot `cycle_time` against `temperature` for the two
series `normal_points` and `anomalies`. Each point includes its machine,
source row and signed score. Only flags include defect count and status.
`excluded_by_reason` maps reasons to original row numbers for reconciliation.

<a id="en-8"></a>

## Validation Strategy

Run `python -m pytest -q`. Tests exercise feature isolation, missing and
nonfinite readings, minimum history, known extreme synthetic observations,
label and score agreement, reproducibility, JSON serialization and the API.
API tests prevent fitting during requests and check older batch reports.
Two runs on the source file produced identical JSON bytes. Metrics, quality
and coverage matched the previous report.

<a id="en-9"></a>

## Assumptions and Limitations

Training and scoring use the same CSV. This is retrospective exploration,
not validation of future performance. No verified labels support accuracy,
precision or recall estimates. The alert rate may create a high review load.
The short sample cannot establish long-term drift. A machine-wide shift
could become part of its own baseline. Review flagged and unflagged events
against sensor logs and operator findings, then evaluate a later time window
against a frozen baseline before using alerts operationally.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**Detección de anomalías de fabricación**

<a id="es-1"></a>

## Descripción del problema

Se buscan combinaciones inusuales de duración y temperatura para revisión del operador. Los registros con defectos cumplen `Defect Count > 0`. Los problemas de calidad indican entradas incompletas o poco fiables. Las anomalías estadísticas son observaciones elegibles aisladas por el modelo. Pueden coincidir las tres categorías. Una alerta aislada no demuestra una falla ni su causa.

<a id="es-2"></a>

## Selección del algoritmo

Isolation Forest explora mediciones numéricas sin averías etiquetadas. Modela combinaciones sin imponer un límite físico o una tasa objetivo de alertas. Ayuda a priorizar investigaciones cuando faltan etiquetas de falla y tolerancias de sensores.

Se compararon un bosque global y bosques independientes con las mismas 2,371 filas elegibles, dos variables y semilla. El global marcó 114 de 289 eventos en MC-001 (39.45%), 106 de 300 en MC-008 (35.33%) y 31 de 297 en MC-005 (10.44%). La mediana de ciclo va de 51.83 en MC-001 a 68.925 en MC-008. La de temperatura va de 38.36 a 51.37. El modelo global puede aislar condiciones normales de máquinas en los extremos. Se eligieron bosques separados para evaluar cada evento con la referencia de su máquina. La comparación descriptiva no permite identificar qué alertas son correctas.

<a id="es-3"></a>

## Funcionamiento de Isolation Forest

Cada árbol elige repetidamente una variable y un corte aleatorio. Las observaciones aisladas con relativamente pocos cortes suelen ser inusuales. El bosque combina profundidades de aislamiento. La función `decision_function` de scikit-learn devuelve el margen con signo respecto al umbral. Un valor negativo corresponde a la predicción −1 y uno no negativo a 1. Cuanto más negativo, mayor aislamiento dentro del modelo. Los valores no son probabilidades de falla ni están calibrados entre máquinas.

<a id="es-4"></a>

## Selección de variables

| Campo | Uso y evidencia |
|---|---|
| Cycle Time, Temperature | Entradas continuas en unidades originales. Los cortes aleatorios no requieren estandarización. |
| Defect Count | Se conserva en alertas para interpretarlas. La media elegible es 0.0304 en Completed y 1.8922 en Rejected. Con tantos ceros, incluir el resultado podría centrar el detector en defectos conocidos. |
| Machine ID | Separa el entrenamiento y la evaluación por máquina. El identificador carece de orden numérico. |
| Product ID | Solo contexto. Entre cinco productos las medianas elegibles de ciclo van de 59.89 a 61.12 y las de temperatura de 44.385 a 45.25. Las pequeñas diferencias agregadas no descartan interacciones por máquina. Otra división reduciría las muestras. |
| Production Status | Se separan los paros. Las medianas elegibles de Completed y Rejected son 60.78 y 59.27 en ciclo y 44.975 y 44.09 en temperatura. Ambos describen intentos de producción. |
| Timestamp | Se conserva en origen para investigar. El periodo breve limita la evidencia de estacionalidad. Usar la fecha directamente podría aislar los extremos del archivo. |

<a id="es-5"></a>

## Preparación de datos

El lote reutiliza el DataFrame tipado y el índice original desde 1. No se imputan ni recortan valores. Cada exclusión recibe el primer motivo aplicable en este orden.

| Motivo | Filas de muestra | Regla |
|---|---:|---|
| quality_error | 11 | Excluir errores críticos de validación, incluidos conteos negativos e identificadores de máquina ausentes. |
| duplicate | 1 | Conservar la primera observación y excluir copias exactas posteriores solo del entrenamiento y la evaluación. |
| non_production | 115 | Excluir paros. Sus 114 ceros y un ciclo ausente no sirven como referencia de producción. |
| missing_or_invalid_measurement | 2 | Exigir ambas variables finitas y ciclo positivo. Las dos exclusiones restantes carecen de temperatura. |
| insufficient_history | 0 | Excluir máquinas completas con menos de 256 filas elegibles. |

Las advertencias estadísticas por sí solas no invalidan la lectura. Ambos valores de 145 siguen disponibles para revisión. Las filas excluidas carecen de puntuación y de etiqueta normal. Las cinco métricas mantienen sus propios criterios por campo.

<a id="es-6"></a>

## Configuración del modelo

| Parámetro | Valor | Justificación |
|---|---|---|
| n_estimators | 100 | Tamaño inicial que equilibra variación entre cortes aleatorios y costo del lote. |
| max_samples | 256 | Muestra fija por árbol entre máquinas. El mismo mínimo garantiza que toda máquina entrenada permite ese tamaño. |
| contamination | auto | Umbral automático del estimador sin imponer una cuota. |
| random_state | 42 | Reproducir cortes con el mismo orden de entrada y entorno de software. |

El mínimo de 256 filas es una decisión técnica sin garantía estadística. Las ocho máquinas tienen de 289 a 304 observaciones elegibles. Un lote pequeño podría no tener máquinas aptas. Cada ejecución entrena una vez por máquina elegible. El servicio HTTP no requiere un modelo serializado.

<a id="es-7"></a>

## Resultados de detección

Ejecuta `python -m src.main` para renovar `output/results.json`. Con el CSV suministrado y scikit-learn 1.10.0 se obtuvieron 2,371 evaluaciones, 129 exclusiones, 1,938 predicciones normales y 433 alertas estadísticas. La tasa es `100 × 433 / 2371 = 18.26233656684943%`. Es nula sin filas evaluadas. De las 433 alertas, 44 presentan defectos positivos.

| Máquina | Evaluadas | Alertas | Normales |
|---|---:|---:|---:|
| MC-001 | 289 | 41 | 248 |
| MC-002 | 300 | 77 | 223 |
| MC-003 | 292 | 37 | 255 |
| MC-004 | 292 | 52 | 240 |
| MC-005 | 297 | 49 | 248 |
| MC-006 | 297 | 57 | 240 |
| MC-007 | 304 | 66 | 238 |
| MC-008 | 300 | 54 | 246 |

Ejemplos del archivo original con puntuaciones redondeadas a seis decimales.

| Fila original | Máquina | Ciclo | Temperatura | Defectos | Estado | Puntuación |
|---|---|---:|---:|---:|---|---:|
| 1889 | MC-001 | 59.26 | 145.0 | 1 | Completed | −0.344385 |
| 667 | MC-003 | 49.08 | 145.0 | 0 | Completed | −0.336840 |
| 864 | MC-008 | 57.18 | 60.54 | 0 | Completed | −0.212770 |

Usa `GET /api/v1/anomalies` o el campo `anomaly_detection` de `GET /api/v1/results`. Grafica `cycle_time` frente a `temperature` para las series `normal_points` y `anomalies`. Cada punto contiene máquina, fila original y puntuación con signo. Solo las alertas incluyen defectos y estado. `excluded_by_reason` relaciona motivos y filas para conciliar el total.

<a id="es-8"></a>

## Estrategia de validación

Ejecuta `python -m pytest -q`. Las pruebas cubren aislamiento de variables, lecturas ausentes y no finitas, historial mínimo, extremos sintéticos conocidos, coherencia entre etiquetas y puntuaciones, reproducibilidad, serialización JSON y API. Las pruebas HTTP impiden entrenar durante peticiones y comprueban informes anteriores. Dos ejecuciones produjeron JSON idéntico byte a byte. Métricas, calidad y cobertura coincidieron con el informe previo.

<a id="es-9"></a>

## Supuestos y limitaciones

El mismo CSV se usa para entrenar y evaluar. La exploración retrospectiva no valida el rendimiento futuro. Sin etiquetas verificadas no pueden estimarse exactitud, precisión ni sensibilidad. La tasa de alertas puede exigir mucha revisión. La muestra breve no establece deriva a largo plazo. Un cambio general de una máquina podría incorporarse a su propia referencia. Antes de utilizar las alertas operativamente, contrasta eventos marcados y normales con registros de sensores y observaciones del personal y evalúa otro periodo contra una referencia fija.

[↑ Table of Contents · Índice](#contents)
