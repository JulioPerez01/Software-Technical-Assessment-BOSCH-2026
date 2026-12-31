# Phase 4 | Manufacturing analytics

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Calculation rules](#en-1) | [Reglas de cálculo](#es-1) |
| 2 | [Report and verification](#en-2) | [Informe y verificación](#es-2) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Phase 4 | Manufacturing analytics**

> Phase 4 describes the original metrics. The current report also includes [anomaly_detection](anomaly_detection.md).

Run `python -m src.main` from the project root. Use `--input` and `--output`
to override the default CSV and JSON paths. The command prints results and
the output location. A failed batch reports the error on stderr and returns
a nonzero exit code.

<a id="en-1"></a>

## Calculation rules

The pipeline calls `process_data` once. Analytics uses the complete typed
batch and checks its length against the quality report. A critical error in
one field does not invalidate unrelated measurements. Duplicate events remain
in all applicable calculations, including row 2401 in the sample.

| Property | Definition | Sample |
|---|---|---|
| total_records | Read original_records from the processing report, excluding the header | 2,500 |
| average_cycle_time | Sum of available nonnegative durations divided by their count | 57.87349238171611 |
| total_defects | Sum of known nonnegative integer defect counts | 383 |
| production_count_by_machine | Count input events by normalized machine ID | 2,498 assigned and 2 unassigned |
| defect_record_percentage | 100 × number of rows with Defect Count > 0 divided by total_records | 9.36% |

The cycle mean includes 114 downtime zeros. Four missing and two negative
durations are excluded, leaving 2,494 observations. This is an all-event
mean in the original unspecified unit. No intermediate rounding is applied.

Machine counts include all statuses. MC-001 through MC-008 have 312, 313,
313, 313, 310, 312, 312 and 313 events respectively. Missing or malformed
IDs share the reserved `unassigned` bucket. No quantity field confirms
whether an event represents one physical unit.

**Error Percentage** counts unique rows with at least one critical validation error, a blank in any of the seven input columns (including Downtime), or an extreme temperature. The batch uses finite readings and linear quartiles. With Q1 = 41.10, Q3 = 48.70 and IQR = 7.60, the outer fences Q1 − 3 × IQR and Q3 + 3 × IQR are 18.30 and 71.50. Only readings strictly outside count. Skip this rule for zero or undefined IQR. These are exploratory limits, not equipment tolerances. The 1.5 × IQR warnings, duplicate status, positive defects and Isolation Forest flags alone do not qualify.

The sample has 11 critical rows, three additional missing temperatures, one additional missing downtime duration and two additional readings of 145. The union gives **17 / 2,500 = 0.68%**. The batch fixes `has_data_error` before filtering. Divide its sum by the selected or grouped event count and multiply by 100. An empty denominator gives null. The separate `is_valid` flag continues to govern critical validation and model eligibility.

**Defect Count.** A record with defects satisfies
`Defect Count > 0`. Each positive row contributes once regardless of its
status or number of defects. The sample has 234 such rows, including 67
completed events. Rejection, downtime and validation flags alone do not
determine this metric.

The two −1 entries remain provisional quality errors. Their counts are
unknown. They are excluded from the defect sum and cannot contribute known
positive events, but both remain in the required percentage denominator.
The reported total and percentage are therefore lower bounds assuming
nonnegative true counts. If no counts are usable, both measures are null.
An unavailable cycle mean is also null. The analytics functions handle a
zero denominator, while ingestion rejects empty and header-only files.

<a id="en-2"></a>

## Report and verification

- `metrics` holds the five results. Machine identifiers remain data keys.
- `data_quality` carries the original processing report unchanged.
- `metric_coverage` lists cycle observations used, unknown defect records
  and confirmed positive rows. A future anomaly section can be added alongside it.

The pipeline serializes strict JSON before replacing the destination via a
temporary file in the same directory. The output directory is ignored by Git.
Run `python -m pytest -q` to check small known batches, missing and negative
fields, one and multiple machines, duplicate retention, empty input behavior,
CLI failures and repeatable output. The sample integration test independently
reads the CSV with the standard library and uses decimal arithmetic to check
the cycle mean.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**Fase 4 | Analítica de fabricación**

> La fase 4 describe las métricas originales. El informe actual también incluye [anomaly_detection](anomaly_detection.md).

Ejecuta `python -m src.main` en la raíz. Usa `--input` y `--output` para cambiar las rutas del CSV y del JSON. El comando imprime los resultados y el destino. Si falla, explica el error en stderr y devuelve un código distinto de cero.

<a id="es-1"></a>

## Reglas de cálculo

El pipeline llama una vez a `process_data`. La analítica usa todo el lote tipado y contrasta su longitud con el informe de calidad. Un error crítico en un campo permite aprovechar mediciones independientes. Los duplicados participan en todos los cálculos aplicables, incluida la fila 2401 de la muestra.

| Propiedad | Definición | Muestra |
|---|---|---|
| total_records | Leer original_records del informe de procesamiento, sin el encabezado | 2,500 |
| average_cycle_time | Suma de duraciones disponibles no negativas dividida entre su cantidad | 57.87349238171611 |
| total_defects | Suma de los conteos enteros conocidos no negativos | 383 |
| production_count_by_machine | Contar eventos de entrada por identificador normalizado de máquina | 2,498 asignados y 2 sin asignar |
| defect_record_percentage | 100 × filas con Defect Count > 0 dividido entre total_records | 9.36% |

La media incluye 114 ceros de paros. Quedan 2,494 observaciones tras excluir cuatro tiempos ausentes y dos negativos. Es la media de todos los estados en la unidad original, sin especificar y sin redondeos intermedios.

Los conteos incluyen todos los estados. De MC-001 a MC-008 hay 312, 313, 313, 313, 310, 312, 312 y 313 eventos. Los identificadores ausentes o mal formados comparten el grupo reservado `unassigned`. Ninguna columna de cantidad confirma si el evento representa una unidad física.

**Error Percentage** cuenta filas únicas con algún error crítico de validación, un campo vacío en cualquiera de las siete columnas (incluso en Downtime) o temperatura extrema. El lote usa lecturas finitas y cuartiles lineales. Con Q1 = 41.10, Q3 = 48.70 e IQR = 7.60, los límites exteriores Q1 − 3 × IQR y Q3 + 3 × IQR son 18.30 y 71.50. Solo cuentan lecturas estrictamente fuera del intervalo. Se omite la regla con IQR cero o indefinido. Son límites exploratorios sin carácter de tolerancia física. Las advertencias a 1.5 × IQR, los duplicados, los defectos positivos y las alertas de Isolation Forest por sí solos no califican.

La muestra tiene 11 filas críticas, tres temperaturas ausentes adicionales, un tiempo de paro ausente adicional y dos lecturas adicionales de 145. La unión da **17 / 2,500 = 0.68%**. El lote fija `has_data_error` antes de filtrar. Divide su suma entre los eventos de la selección o grupo y multiplica por 100. Sin eventos la tasa es nula. La marca independiente `is_valid` sigue determinando la validación crítica y la elegibilidad del modelo.

**Defect Count.** Un registro con defectos cumple `Defect Count > 0`. Cada fila positiva cuenta una vez, independientemente del estado o la cantidad de defectos. Hay 234 filas así, incluidas 67 completadas. El rechazo, el paro o las alertas de validación por sí solos no determinan esta métrica.

Los dos valores −1 siguen como errores provisionales de calidad. Sus conteos desconocidos quedan fuera de la suma y de los positivos confirmados, pero ambos permanecen en el denominador obligatorio. Si los conteos reales son no negativos, el total y la tasa representan límites inferiores. Sin conteos utilizables ambas medidas son nulas. La media sin tiempos disponibles también es nula. Las funciones contemplan denominadores cero, aunque la ingesta rechaza archivos vacíos o con solo encabezado.

<a id="es-2"></a>

## Informe y verificación

- `metrics` contiene los cinco resultados. Las claves de máquina son datos.
- `data_quality` conserva el informe de procesamiento sin cambios.
- `metric_coverage` indica los tiempos usados, las filas de conteo desconocido y las positivas confirmadas. En esta fase se previó añadir una sección de anomalías.

El pipeline serializa JSON estricto antes de sustituir el destino mediante un archivo temporal en el mismo directorio. Git ignora los resultados generados. Ejecuta `python -m pytest -q` para comprobar lotes pequeños conocidos, ausencias, negativos, una o varias máquinas, conservación de duplicados, entradas vacías, fallos de la CLI y reproducibilidad. La prueba de integración lee el CSV de forma independiente con la biblioteca estándar y comprueba la media mediante aritmética decimal.

[↑ Table of Contents · Índice](#contents)
