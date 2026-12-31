# Manufacturing Dashboard | Exploratory data analysis

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Dataset Overview](#en-1) | [Descripción general del conjunto de datos](#es-1) |
| 2 | [Data Dictionary](#en-2) | [Diccionario de datos](#es-2) |
| 3 | [Data Quality Assessment](#en-3) | [Evaluación de la calidad de los datos](#es-3) |
| 4 | [Business Metrics Mapping](#en-4) | [Correspondencia entre requisitos y métricas de negocio](#es-4) |
| 5 | [Proposed Validation Rules](#en-5) | [Reglas de validación propuestas](#es-5) |
| 6 | [Anomaly Detection Feasibility](#en-6) | [Viabilidad de la detección de anomalías](#es-6) |
| 7 | [Assumptions and Limitations](#en-7) | [Supuestos y limitaciones](#es-7) |
| 8 | [Recommendations](#en-8) | [Recomendaciones](#es-8) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Manufacturing Dashboard | Exploratory data analysis**

> Historical exploration before implementation. For adopted rules see [processing](data_processing.md) and [metrics](analytics.md).

<a id="en-1"></a>

## Dataset Overview

The source is [data/sample_data.csv](../data/sample_data.csv). This read-only review covers **2,500 data rows and 7 columns**. The header is excluded and the first record is numbered 1. No values were corrected, imputed or removed. No model was trained during exploration.

SHA-256: `782801f53fa76ce9ae3729dd22515f26da099161337bb2715ba65040f0aded35`

Each row appears to describe a machine event associated with a product. The file contains 8 identified machines, 5 products and 3 statuses. Without an event identifier or a quantity field, a one-to-one relationship between rows and physical units needs confirmation.

Of 2,500 timestamps, 2,498 parse correctly. The period runs from 2026-11-02 06:00:00 to 2026-11-07 10:57:00. Valid timestamps in file order give 2,493 three-minute intervals, three six-minute intervals and one zero-length interval. Two long intervals contain invalid timestamps. The third follows the duplicate and the 2026-11-07 06:00:00 timestamp is absent. This pattern cannot establish whether an event was lost or what values it would have contained.

<a id="en-2"></a>

## Data Dictionary

CSV fields are text. Types and meanings are inferred from observed values. The file specifies neither time zone nor physical units.

| Exact column name | Inferred type | Likely meaning | Observed examples | Unit |
|---|---|---|---|---|
| Timestamp | Temporal, naive date and time | Event time | 2026-11-02 06:00:00 | Second precision |
| Machine ID | Categorical string | Machine identifier | MC-001, MC-008 | None |
| Product ID | Categorical string | Product reference | PRD-001, PRD-005 | None |
| Cycle Time | Continuous decimal | Production cycle duration | 47.72, 0.0 | Unknown |
| Production Status | Categorical string | Outcome or operating state | Completed, Rejected, Downtime | None |
| Defect Count | Discrete integer | Defects reported for the event | 0, 1, 2, 3 | Defects |
| Temperature | Continuous decimal | Associated sensor reading | 42.16, 145.0 | Unknown |

<a id="en-3"></a>

## Data Quality Assessment

### Structure and field review

All rows have seven fields. There are **9 empty cells in 9 rows** (0.36% of rows). There are no whitespace-only fields, leading or trailing spaces or textual null markers. Populated numeric values parse with expected types. Precision varies between one and two decimal places with consistent decimal points. Populated categories show no unexpected case, spelling or identifier format differences.

| Field | Empty cells | Other observations or checks | Affected rows |
|---|---:|---|---|
| Timestamp | 0 | 2 occurrences of `invalid_timestamp` | 421, 1721 |
| Machine ID | 2 | All populated identifiers use `MC-` and three digits | 981, 1981 |
| Product ID | 0 | All use `PRD-` and three digits | None |
| Cycle Time | 4 | 2 negative durations of −5.0 | Empty at 72, 385, 1128, 2095. Negative at 334, 1445 |
| Production Status | 0 | 3 consistent labels | None |
| Defect Count | 0 | 2 counts of −1 | 1211, 2211 |
| Temperature | 3 | No negative values | Empty at 156, 906, 1765 |

Comparing all seven fields yields 2,499 distinct rows. Rows 2400 and 2401 match in every field, including MC-008 at 2026-11-07 05:57:00. The second occurrence adds one row (0.04%). It could inflate machine counts and overweight an observation during training. Both occurrences remain in the file and raw summaries.

### Status and defects

| Status | Rows | Percentage | Negative count | Zero defects | Positive count |
|---|---:|---:|---:|---:|---:|
| Completed | 2,218 | 88.72% | 2 | 2,149 | 67 |
| Rejected | 167 | 6.68% | 0 | 0 | 167 |
| Downtime | 115 | 4.60% | 0 | 115 | 0 |

All `Rejected` records report defects, and 67 `Completed` records also report one defect each. Completing a cycle with defects might be allowed. A business rule is needed before classifying these rows as inconsistent. All 114 zero cycle times belong to `Downtime`. The remaining event in that status has a blank duration.

### Numeric profile and possible outliers

**Current reporting decision after exploration.** **Error Percentage** counts unique rows with at least one critical validation error, a blank in any of the seven input columns (including Downtime), or an extreme temperature. The batch uses finite readings and linear quartiles. With Q1 = 41.10, Q3 = 48.70 and IQR = 7.60, the outer fences Q1 − 3 × IQR and Q3 + 3 × IQR are 18.30 and 71.50. Only readings strictly outside count. Skip this rule for zero or undefined IQR. These are exploratory limits, not equipment tolerances. The 1.5 × IQR warnings, duplicate status, positive defects and Isolation Forest flags alone do not qualify.

The sample has 11 critical rows, three additional missing temperatures, one additional missing downtime duration and two additional readings of 145. The union gives **17 / 2,500 = 0.68%**. The batch fixes `has_data_error` before filtering. Divide its sum by the selected or grouped event count and multiply by 100. An empty denominator gives null. The separate `is_valid` flag continues to govern critical validation and model eligibility.

Statistics include every populated value per column, including negatives and repeated rows. Quartiles use linear interpolation at zero-based index `(n - 1) × p`. Fences are `Q1 − 1.5 × IQR` and `Q3 + 1.5 × IQR`, where `IQR = Q3 − Q1`. These review thresholds apply only to this sample.

| Field | n | Minimum | Q1 | Median | Q3 | Maximum | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cycle Time | 2,496 | −5 | 53.6875 | 60.03 | 66.4025 | 86.17 | 57.8231 |
| Defect Count | 2,500 | −1 | 0 | 0 | 0 | 3 | 0.1524 |
| Temperature | 2,497 | 29.41 | 41.10 | 44.88 | 48.70 | 145 | 44.9496 |

- Cycle fences of 34.615 and 85.475 identify 118 values. The 116 lower observations comprise 114 `Downtime` zeros and two negatives. The two higher values are 85.82 and 86.17 on MC-008 (rows 1096 and 2008).
- Temperature fences of 29.70 and 60.10 identify six readings. Low readings are 29.41 and 29.51. High readings are 60.54, 62.28 and two instances of 145. Check both 145 readings against sensor logs (rows 667 and 1889).
- Defect counts have zero IQR. This rule would flag all 234 positive counts and both negatives. Validate the count and consider production status for this variable.

<a id="en-4"></a>

## Business Metrics Mapping

These descriptive comparisons identify each denominator. At exploration time, reporting rules awaited approval. Each calculation uses only the fields it needs.

| Requirement | Proposed fields and formula | Observed result and open decision |
|---|---|---|
| Total input records | Count all data rows before validation or deduplication | 2,500 including the repeated row |
| Average cycle time | Divide the sum of eligible `Cycle Time` values by their count | All numeric values give 57.8231 (n=2,496). Positive Completed or Rejected cycles give 60.6456 (n=2,380). Positive Completed cycles alone give 60.7187 (n=2,213). Confirm eligibility and units. |
| Total defects | Sum `Defect Count` | Raw sum 381. Nonnegative sum 383. Determine whether −1 indicates a special code or correction before choosing a rule. |
| Production count by machine | Group by `Machine ID` and count eligible rows | Compare all events, attempts (Completed + Rejected) and completed cycles below. Keep an unassigned group for reconciliation. |
| Percentage of records with errors | 100 × rows meeting the agreed error condition / all input rows | Rejected gives 167/2,500 = 6.68%. Positive defects give 234/2,500 = 9.36%. Any status other than Completed gives 282/2,500 = 11.28%, including downtime. |

There is no explicit error flag. If “error” means a critical validation failure, the rules below give 11/2,500 = 0.44%. Distinguish data quality, process outcomes and future anomaly alerts. Count each affected record once regardless of defect quantity. When no rows meet the inclusion criteria, report the rate or average as undefined.

### Machine comparison

Medians use populated values per field for `Completed` rows. Counts include the duplicate. Unassigned groups blank machine identifiers in the report.

| Machine ID | Events | Attempts | Completed | Median cycle time | Median temperature |
|---|---:|---:|---:|---:|---:|
| MC-001 | 312 | 291 | 269 | 51.795 | 38.36 |
| MC-002 | 313 | 301 | 278 | 54.285 | 41.03 |
| MC-003 | 313 | 294 | 274 | 56.69 | 41.935 |
| MC-004 | 313 | 293 | 271 | 58.77 | 44.06 |
| MC-005 | 310 | 299 | 279 | 61.57 | 45.36 |
| MC-006 | 312 | 298 | 270 | 64.97 | 47.72 |
| MC-007 | 312 | 305 | 290 | 67.04 | 49.20 |
| MC-008 | 313 | 302 | 285 | 69.01 | 51.36 |
| Unassigned | 2 | 2 | 2 | 56.455 | 48.955 |
| Total | 2,500 | 2,385 | 2,218 | — | — |

<a id="en-5"></a>

## Proposed Validation Rules

This severity classification is provisional. A critical error prevents use of the affected field pending review. Retain the original row and allow other metrics to use valid fields. Warnings identify cases for review.

| Column or scope | Critical errors | Warnings or accepted cases |
|---|---|---|
| Timestamp | Missing or invalid date or time under `YYYY-MM-DD HH:MM:SS` | Investigate repeated event keys and time gaps across the dataset. Avoid guessing timestamps. |
| Machine ID | Missing or outside `^MC-[0-9]{3}$` | Check new well-formed identifiers against equipment inventory. |
| Product ID | Missing or outside `^PRD-[0-9]{3}$` | Verify new codes in the product catalog. |
| Cycle Time | Nonfinite, nonnumeric, negative or missing during an attempt | Allow zero during Downtime. Review absent or positive durations during downtime, zero attempts and unusual positive times. |
| Production Status | Blank or unknown on status-dependent reports | Start with Completed, Rejected and Downtime. Confirm vocabulary before mapping synonyms. |
| Defect Count | Missing, noninteger or negative | Provisionally allow positives in Completed. Review aggregate association with statuses. |
| Temperature | Present but nonnumeric or nonfinite | Flag missing readings and statistical extremes. Consult sensor specifications before setting hard limits. |
| Whole row | Wrong field count | Mark exact repetitions after the first occurrence for review. |

Applying these rules with critical errors taking precedence gives the following distribution.

| Classification | Rows | Percentage | Reason |
|---|---:|---:|---|
| Critical errors | 11 | 0.44% | 2 invalid timestamps, 2 blank machine IDs, 3 attempts without duration, 2 negative durations and 2 negative counts |
| Warnings | 13 | 0.52% | 1 missing downtime cycle, 3 absent temperatures, 6 extreme temperatures, 2 high cycles and 1 additional copy |
| Valid records | 2,476 | 99.04% | No row-level issues under this proposal |

These groups are mutually exclusive. Time gaps and the meaning of `Completed` with defects require dataset-level review and fall outside these row counts. A valid record may describe rejected production or downtime.

<a id="en-6"></a>

## Anomaly Detection Feasibility

Isolation Forest is feasible as an exploratory baseline. The initial question is whether the combination of duration and temperature is unusual for a particular machine during production.

| Variable | Proposed treatment | Rationale |
|---|---|---|
| Cycle Time, Temperature | Primary numeric features | Identify unusual durations, sensor readings or combinations. |
| Machine ID | Grouping key for machine baselines | Completed medians differ by 17.215 cycle units and 13 temperature units between MC-001 and MC-008. A global threshold could flag normal machine differences. |
| Product ID | Keep for review and grouped analysis | Completed product cycle medians range from 59.91 to 61.30. Check within-machine product effects before adding categories. |
| Defect Count | Initially exclude and later compare scores by count | There are 2,264 zeros. Including this variable might mainly detect known quality outcomes. |
| Production Status | Separate downtime and retain outcomes for review | Zero-duration downtime cycles reflect a different mode. Rejection is a process outcome and alone cannot confirm an anomaly. |
| Timestamp | Order events and assess the model over time | Raw dates can isolate first or last records. The window is too short for weekly patterns. |

For the first experiment, compare a pooled numeric baseline with a model that subtracts the machine median from each value and divides by that machine’s IQR. Calculate baselines on training periods only. Specify handling of zero IQR and new machines. Tree splits require no standardization. The proposed adjustment accounts for machine differences. Separate models would have only 285–305 attempts per identified machine before quality checks. If nominal identifiers become features, consider *one-hot encoding* to avoid imposing numeric order.

Before fitting, separate downtime, validate numeric input, resolve duplicates and exclude missing measurements from the first two-feature experiment. Machine-relative scores require machine IDs. Invalid timestamps prevent reliable temporal splits. Investigate whether extremes reflect sensor faults or real process events. Automatic clipping could hide events of interest.

<a id="en-7"></a>

## Assumptions and Limitations

- The sample covers about five days, insufficient for long-term changes, shift effects or seasonality.
- No verified anomaly labels, expected anomaly rate, sensor limits or machine tolerances were supplied. The rejection rate cannot establish model accuracy or an alert threshold.
- Identifier patterns, allowed statuses and proposed severities derive from this file. Confirm applicability to future batches.
- The source specifies neither physical units for cycle time and temperature nor time zone, event uniqueness or whether defect counts include corrections.

<a id="en-8"></a>

## Recommendations

1. Confirm the error condition, production population, cycle mean denominator, units and meaning of −1 with the assessment owner.
2. Compare the repeated event, missing values and both 145 readings with source logs. Preserve row numbers for traceability.
3. Agree on eligibility by field and show denominators alongside metrics. Reconcile machine group counts against all selected rows.
4. After approval, test validation against observed cases. In a later modeling phase, review score-ranked alerts with operators on a subsequent period and compare alert rates by machine and product before selecting a threshold.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**Manufacturing Dashboard | Análisis exploratorio de datos**

> Exploración histórica previa a la implementación. Consulta las reglas adoptadas de [procesamiento](data_processing.md) y [métricas](analytics.md).

<a id="es-1"></a>

## Descripción general del conjunto de datos

La fuente es [data/sample_data.csv](../data/sample_data.csv). El análisis se
realizó en modo de solo lectura y abarca las **2,500 filas de datos y 7 columnas**.
Se excluye el encabezado. La numeración comienza en 1 para el primer registro.
No se corrigieron, imputaron ni eliminaron valores. Tampoco se entrenó ningún modelo.

SHA-256: `782801f53fa76ce9ae3729dd22515f26da099161337bb2715ba65040f0aded35`

Cada fila parece describir un evento de una máquina asociado a un producto.
El archivo contiene 8 máquinas identificadas, 5 productos y 3 estados. Como
no incluye un identificador de evento ni una columna de cantidad, hace falta
confirmar si cada fila corresponde a una unidad física.

De las 2,500 marcas de tiempo, 2,498 se interpretan correctamente. El periodo
abarca desde 2026-11-02 06:00:00 hasta 2026-11-07 10:57:00. Al recorrer las
marcas válidas en el orden del archivo, se observan 2,493 intervalos de tres
minutos, tres de seis minutos y uno de duración cero. Dos de los intervalos
largos contienen marcas de tiempo inválidas. El tercero aparece después del
duplicado y falta la marca de 2026-11-07 06:00:00. Este patrón no permite
determinar si se perdió un evento ni qué valores habría tenido.

<a id="es-2"></a>

## Diccionario de datos

El CSV almacena los campos como texto. Los tipos y significados se infieren de
los valores observados. El archivo no especifica la zona horaria ni las unidades físicas.

| Nombre exacto de la columna | Tipo inferido | Significado probable | Ejemplos observados | Unidad |
|---|---|---|---|---|
| Timestamp | Temporal, fecha y hora sin zona horaria | Momento del evento | 2026-11-02 06:00:00 | Precisión de segundos |
| Machine ID | Cadena categórica | Identificador de la máquina | MC-001, MC-008 | Ninguna |
| Product ID | Cadena categórica | Referencia del producto | PRD-001, PRD-005 | Ninguna |
| Cycle Time | Decimal continuo | Duración de un ciclo de producción | 47.72, 0.0 | Desconocida |
| Production Status | Cadena categórica | Resultado o estado operativo | Completed, Rejected, Downtime | Ninguna |
| Defect Count | Entero discreto | Defectos registrados en el evento | 0, 1, 2, 3 | Defectos |
| Temperature | Decimal continuo | Lectura del sensor asociada al evento | 42.16, 145.0 | Desconocida |

<a id="es-3"></a>

## Evaluación de la calidad de los datos

### Revisión de la estructura y los campos

Todas las filas tienen siete campos. Hay **9 celdas vacías en 9 filas** (0.36% de
las filas). No hay campos compuestos solo por espacios, espacios iniciales o
finales ni indicadores textuales de valores nulos. Todos los campos numéricos
con datos se pueden interpretar según el tipo esperado. La precisión varía
entre uno y dos decimales y siempre se usa el punto decimal. En las categorías
con datos no se detectaron variaciones inesperadas de mayúsculas, ortografía
o formato de los identificadores.

| Campo | Celdas vacías | Otras observaciones o comprobaciones | Filas afectadas |
|---|---:|---|---|
| Timestamp | 0 | 2 apariciones del texto `invalid_timestamp` | 421, 1721 |
| Machine ID | 2 | Todos los identificadores presentes tienen el prefijo `MC-` y tres dígitos | 981, 1981 |
| Product ID | 0 | Todos tienen el prefijo `PRD-` y tres dígitos | Ninguna |
| Cycle Time | 4 | 2 duraciones negativas de −5.0 | Vacías en 72, 385, 1128, 2095. Negativas en 334, 1445 |
| Production Status | 0 | 3 etiquetas uniformes | Ninguna |
| Defect Count | 0 | 2 conteos de −1 | 1211, 2211 |
| Temperature | 3 | Sin valores negativos | Vacías en 156, 906, 1765 |

Al comparar los siete campos, se identifican 2,499 filas distintas. Las filas
2400 y 2401 coinciden en todos los campos, incluida la máquina MC-008 a las
2026-11-07 05:57:00. La segunda aparición representa una fila adicional (0.04%).
Puede inflar el conteo por máquina y dar más peso a una observación durante
el entrenamiento. Ambas apariciones se conservan en el archivo y en los
resúmenes de los datos originales.

### Relación entre el estado y los defectos

| Estado | Filas | Porcentaje | Conteo negativo | Sin defectos | Conteo positivo |
|---|---:|---:|---:|---:|---:|
| Completed | 2,218 | 88.72% | 2 | 2,149 | 67 |
| Rejected | 167 | 6.68% | 0 | 0 | 167 |
| Downtime | 115 | 4.60% | 0 | 115 | 0 |

Todos los registros con estado `Rejected` indican defectos, pero 67 registros
con estado `Completed` también indican un defecto cada uno. Es posible que
se permita completar un ciclo con defectos. Hace falta conocer la regla de
negocio antes de clasificar estas filas como inconsistentes. Los 114 tiempos
de ciclo iguales a cero corresponden a `Downtime`. En el registro restante
de ese estado, el tiempo de ciclo está vacío.

### Perfil numérico y posibles valores atípicos

**Decisión posterior al análisis exploratorio.** **Error Percentage** cuenta filas únicas con algún error crítico de validación, un campo vacío en cualquiera de las siete columnas (incluso en Downtime) o temperatura extrema. El lote usa lecturas finitas y cuartiles lineales. Con Q1 = 41.10, Q3 = 48.70 e IQR = 7.60, los límites exteriores Q1 − 3 × IQR y Q3 + 3 × IQR son 18.30 y 71.50. Solo cuentan lecturas estrictamente fuera del intervalo. Se omite la regla con IQR cero o indefinido. Son límites exploratorios sin carácter de tolerancia física. Las advertencias a 1.5 × IQR, los duplicados, los defectos positivos y las alertas de Isolation Forest por sí solos no califican.

La muestra tiene 11 filas críticas, tres temperaturas ausentes adicionales, un tiempo de paro ausente adicional y dos lecturas adicionales de 145. La unión da **17 / 2,500 = 0.68%**. El lote fija `has_data_error` antes de filtrar. Divide su suma entre los eventos de la selección o grupo y multiplica por 100. Sin eventos la tasa es nula. La marca independiente `is_valid` sigue determinando la validación crítica y la elegibilidad del modelo.

Las estadísticas incluyen todos los valores presentes en cada columna, incluidos
los negativos y las filas repetidas. Los cuartiles se calculan por interpolación
lineal en el índice `(n - 1) × p`, con índices que comienzan en cero. Los límites
son `Q1 − 1.5 × IQR` y `Q3 + 1.5 × IQR`, donde el rango intercuartílico es
`IQR = Q3 − Q1`. Estos umbrales de revisión solo se aplican a esta muestra.

| Campo | n | Mínimo | Q1 | Mediana | Q3 | Máximo | Promedio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cycle Time | 2,496 | −5 | 53.6875 | 60.03 | 66.4025 | 86.17 | 57.8231 |
| Defect Count | 2,500 | −1 | 0 | 0 | 0 | 3 | 0.1524 |
| Temperature | 2,497 | 29.41 | 41.10 | 44.88 | 48.70 | 145 | 44.9496 |

- Los límites de tiempo de ciclo de 34.615 y 85.475 señalan 118 valores.
  Los 116 inferiores corresponden a 114 ceros de `Downtime` y dos negativos.
  Los dos superiores son 85.82 y 86.17, ambos de MC-008 (filas 1096 y 2008).
- Los límites de temperatura de 29.70 y 60.10 señalan seis lecturas. Las bajas
  son 29.41 y 29.51. Las altas son 60.54, 62.28 y 145 en dos ocasiones.
  Conviene contrastar ambas lecturas de 145 con los registros de los sensores
  (filas 667 y 1889).
- El rango intercuartílico de los conteos de defectos es cero. Esta regla
  señalaría los 234 conteos positivos y ambos negativos. Para esta variable
  conviene validar el conteo y considerar el estado de producción.

<a id="es-4"></a>

## Correspondencia entre requisitos y métricas de negocio

Estas comparaciones descriptivas indican qué denominador se usa en cada caso.
Las reglas para elaborar los informes están pendientes de aprobación. Cada
cálculo usa solo los campos que necesita.

| Requisito | Columnas y fórmula propuesta | Resultado observado y decisión pendiente |
|---|---|---|
| Total de registros de entrada | Contar todas las filas de datos antes de validar o eliminar duplicados | 2,500, incluida la fila repetida |
| Tiempo de ciclo promedio | Dividir la suma de los valores de `Cycle Time` que cumplen el criterio entre su cantidad | Todos los valores numéricos dan 57.8231 (n=2,496). Los ciclos positivos de Completed o Rejected dan 60.6456 (n=2,380). Solo los ciclos positivos de Completed dan 60.7187 (n=2,213). Confirmar el criterio de inclusión y las unidades. |
| Total de defectos | Sumar `Defect Count` | La suma directa es 381. Los valores no negativos suman 383. Determinar si −1 representa un código especial o una corrección antes de elegir una regla. |
| Conteo de producción por máquina | Agrupar por `Machine ID` y contar las filas que cumplen el criterio | Comparar todos los eventos, los intentos (Completed + Rejected) y los ciclos completados en la tabla siguiente. Conservar un grupo sin asignar para cuadrar los totales. |
| Porcentaje de registros con errores | 100 × cantidad de filas que cumplen la condición de error acordada / total de filas de entrada | Con Rejected se obtiene 167/2,500 = 6.68%. Con defectos positivos, 234/2,500 = 9.36%. Con cualquier estado distinto de Completed, 282/2,500 = 11.28%, incluidas las paradas. |

No existe un indicador explícito de error. Si «error» significa un fallo crítico
de validación, las reglas propuestas a continuación dan 11/2,500 = 0.44%.
Conviene distinguir la calidad de los datos, los resultados del proceso y las
futuras alertas de anomalías. Cada registro afectado se cuenta una sola vez,
aunque tenga varios defectos. Si ninguna fila cumple los criterios de inclusión,
la tasa o el promedio se debe indicar como indefinido.

### Comparación por máquina

Las medianas se calculan por separado para cada campo con los valores presentes
en las filas de estado `Completed`. Los conteos incluyen el duplicado. La etiqueta
«Sin asignar» agrupa los identificadores de máquina vacíos en el informe.

| Machine ID | Eventos | Intentos | Completados | Mediana del tiempo de ciclo | Mediana de temperatura |
|---|---:|---:|---:|---:|---:|
| MC-001 | 312 | 291 | 269 | 51.795 | 38.36 |
| MC-002 | 313 | 301 | 278 | 54.285 | 41.03 |
| MC-003 | 313 | 294 | 274 | 56.69 | 41.935 |
| MC-004 | 313 | 293 | 271 | 58.77 | 44.06 |
| MC-005 | 310 | 299 | 279 | 61.57 | 45.36 |
| MC-006 | 312 | 298 | 270 | 64.97 | 47.72 |
| MC-007 | 312 | 305 | 290 | 67.04 | 49.20 |
| MC-008 | 313 | 302 | 285 | 69.01 | 51.36 |
| Sin asignar | 2 | 2 | 2 | 56.455 | 48.955 |
| Total | 2,500 | 2,385 | 2,218 | — | — |

<a id="es-5"></a>

## Reglas de validación propuestas

Esta clasificación por gravedad es provisional. Un error crítico impide usar
el campo afectado sin revisión previa. Se propone conservar la fila original
y permitir que otras métricas usen los campos válidos. Las advertencias
indican casos que conviene revisar.

| Columna o alcance | Errores críticos | Advertencias o casos aceptados |
|---|---|---|
| Timestamp | Fecha u hora ausente o inválida según el formato `YYYY-MM-DD HH:MM:SS` | Revisar las claves de evento repetidas y los saltos en la secuencia temporal del conjunto. Evitar suponer marcas de tiempo. |
| Machine ID | Identificador ausente o que incumple el patrón `^MC-[0-9]{3}$` | Verificar los identificadores nuevos con formato válido en el inventario de equipos. |
| Product ID | Identificador ausente o que incumple el patrón `^PRD-[0-9]{3}$` | Verificar los códigos nuevos en el catálogo de productos. |
| Cycle Time | Valor no finito, no numérico, negativo o ausente durante un intento de producción | Aceptar cero durante Downtime. Revisar tiempos de ciclo ausentes o positivos durante paradas, ceros en intentos de producción y tiempos positivos inusuales. |
| Production Status | Estado vacío o desconocido para informes que dependen del estado | Usar inicialmente Completed, Rejected y Downtime. Confirmar el vocabulario antes de establecer equivalencias. |
| Defect Count | Valor ausente, no entero o negativo | Aceptar provisionalmente conteos positivos en Completed. Revisar la relación con los estados en los datos agregados. |
| Temperature | Valor presente pero no numérico o no finito | Señalar lecturas ausentes y extremos estadísticos. Consultar las especificaciones del sensor antes de fijar límites estrictos. |
| Fila completa | Cantidad incorrecta de campos | Marcar para revisión las repeticiones exactas posteriores a la primera aparición. |

Al aplicar estas reglas y dar prioridad a los errores críticos, se obtiene la siguiente distribución.

| Clasificación | Filas | Porcentaje | Motivo |
|---|---:|---:|---|
| Errores críticos | 11 | 0.44% | 2 marcas de tiempo inválidas, 2 identificadores de máquina vacíos, 3 intentos sin duración, 2 duraciones negativas y 2 conteos negativos |
| Advertencias | 13 | 0.52% | 1 tiempo de ciclo ausente durante una parada, 3 temperaturas ausentes, 6 temperaturas extremas, 2 tiempos de ciclo altos y 1 copia adicional |
| Registros válidos | 2,476 | 99.04% | Sin incidencias por fila según esta propuesta |

Los grupos son mutuamente excluyentes. Los saltos en la secuencia temporal y
la interpretación de `Completed` con defectos requieren revisar el conjunto de
datos y quedan fuera de estos conteos por fila. Un registro válido puede
describir producción rechazada o una parada.

<a id="es-6"></a>

## Viabilidad de la detección de anomalías

Isolation Forest es viable como modelo inicial para la exploración. La primera
pregunta es si la combinación del tiempo de ciclo y la temperatura resulta
inusual para una máquina determinada durante la producción.

| Variable | Tratamiento propuesto | Justificación |
|---|---|---|
| Cycle Time, Temperature | Variables numéricas principales | Permiten detectar duraciones, lecturas de sensores y combinaciones inusuales. |
| Machine ID | Clave de agrupación para establecer referencias por máquina | Entre MC-001 y MC-008, las medianas de Completed difieren en 17.215 unidades de tiempo de ciclo y 13 de temperatura. Un umbral global podría señalar diferencias normales entre máquinas. |
| Product ID | Conservar para revisión y análisis por grupos | Las medianas del tiempo de ciclo por producto en Completed van de 59.91 a 61.30. Comprobar el efecto del producto dentro de cada máquina antes de incorporar categorías. |
| Defect Count | Excluir inicialmente y comparar después las puntuaciones según el conteo | Hay 2,264 ceros. Incluir esta variable podría hacer que el detector identifique principalmente resultados de calidad ya conocidos. |
| Production Status | Separar las paradas y conservar los resultados para revisión | Los ciclos de duración cero durante las paradas corresponden a un modo de operación distinto. El rechazo es un resultado del proceso y por sí solo no confirma una anomalía. |
| Timestamp | Usar para ordenar los eventos y evaluar el modelo en el tiempo | Las fechas sin transformar pueden aislar los primeros o últimos registros. El periodo es demasiado corto para establecer patrones semanales. |

Para el primer experimento, conviene comparar un modelo de referencia que
agrupe los datos numéricos de todas las máquinas con otro que reste a cada
valor la mediana de su máquina y divida la diferencia entre el rango
intercuartílico de esa máquina. Las referencias deben calcularse solo con el
periodo de entrenamiento. Hay que definir cómo tratar un rango intercuartílico
igual a cero y las máquinas nuevas. Las divisiones de los árboles no requieren
estandarización. El ajuste propuesto tiene en cuenta las diferencias entre
máquinas. Al entrenar modelos separados, cada máquina identificada tendría solo
285–305 intentos antes de los controles de calidad. Si más adelante se usan
identificadores nominales como entradas del modelo, conviene aplicar
codificación binaria por categoría (*one-hot encoding*) para evitar imponer
un orden numérico.

Antes del entrenamiento, conviene separar las paradas, validar las entradas
numéricas, resolver los duplicados y excluir del primer experimento con dos
variables los registros con mediciones faltantes. Sin identificador de máquina
no se puede calcular una puntuación relativa a esa máquina. Las marcas de
tiempo inválidas impiden separar los datos por periodos de forma fiable.
Conviene investigar si las lecturas extremas reflejan fallos del sensor o
eventos reales del proceso. Recortarlas automáticamente podría ocultar los
eventos de interés.

<a id="es-7"></a>

## Supuestos y limitaciones

- La muestra cubre unos cinco días. Este periodo no permite establecer cambios
  a largo plazo, efectos de los turnos ni estacionalidad.
- No se proporcionaron etiquetas de anomalías verificadas, una tasa esperada
  de anomalías, límites de los sensores ni tolerancias por máquina. La tasa
  de rechazo no permite inferir la exactitud del modelo ni el umbral de alerta.
- Los patrones de identificadores, los estados permitidos y los niveles de
  gravedad propuestos se basan en este archivo. Hay que confirmar si son
  aplicables a lotes futuros.
- La fuente no especifica las unidades de tiempo de ciclo y temperatura, la
  zona horaria, si cada evento es único ni si los conteos de defectos incluyen
  correcciones.

<a id="es-8"></a>

## Recomendaciones

1. Confirmar con la persona responsable de la evaluación la condición de error,
   qué registros cuentan como producción, el denominador del promedio de tiempo
   de ciclo, las unidades y el significado de −1.
2. Contrastar el evento repetido, los valores ausentes y las dos lecturas de 145
   con los registros de origen. Conservar los números de fila para mantener la
   trazabilidad.
3. Acordar los criterios de inclusión por campo y mostrar los denominadores
   junto con las métricas. Comprobar que la suma de los grupos por máquina
   coincida con el total de registros seleccionados.
4. Tras la aprobación, probar la validación con los casos observados. En una
   fase posterior de modelado, revisar con los operadores las alertas ordenadas
   por puntuación en un periodo posterior y comparar las tasas de alerta por
   máquina y producto antes de elegir un umbral.

[↑ Table of Contents · Índice](#contents)
