# Phase 3 | CSV processing and validation

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Interface](#en-1) | [Interfaz](#es-1) |
| 2 | [File and record handling](#en-2) | [Tratamiento del archivo y los registros](#es-2) |
| 3 | [Validation rules](#en-3) | [Reglas de validación](#es-3) |
| 4 | [Interpreting the report](#en-4) | [Interpretación del informe](#es-4) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Phase 3 | CSV processing and validation**

<a id="en-1"></a>

## Interface

From the repository root with Pandas installed, call the function directly.

```python
from src.processing import process_data

data, report = process_data()  # Defaults to the repository sample
invalid = data.loc[~data["is_valid"]]
duplicates = data.loc[data["is_duplicate"]]
```

An optional string or Path selects another file. Relative paths resolve from
the working directory. The function returns a DataFrame and a JSON-compatible
dictionary without writing files. The [README](../README.md) shows how to
save the report under the ignored output directory.

<a id="en-2"></a>

## File and record handling

1. Read a comma-delimited UTF-8 file with an optional BOM. Check headers and
   record width with the CSV parser before Pandas can pad short rows or infer
   an index. This requires two passes over the file. Missing files raise
   FileNotFoundError. Other I/O failures raise OSError. Empty or header-only
   files, invalid UTF-8, malformed CSV, incorrect widths, blank or duplicate
   headers and missing required columns raise ValueError. A structural failure
   stops the batch to avoid silently shifting or dropping records.
2. Load fields as strings. Assign the one-based logical record number to the
   source_row index, excluding the header. Compare all original decoded fields
   for exact duplicates before normalization. Flag only subsequent copies.
   Extra columns participate in duplicate checks but are omitted from the typed output.
3. Lowercase headers and replace whitespace runs with underscores. Trim values.
   Count empty or whitespace-only fields as missing before conversion. Literal
   tokens such as NA remain distinguishable from blanks. Normalize identifier
   case to uppercase and status labels to initial uppercase.
4. Retain every record in input order. Failed conversions become missing typed
   values with a separate error code. Negative numbers remain visible.
   Use source_row to recover the original text from the unchanged input.

<a id="en-3"></a>

## Validation rules

| Required input | Output field | Rules |
|---|---|---|
| Timestamp | timestamp | Require a valid calendar timestamp in YYYY-MM-DD HH:MM:SS format. No timezone is inferred. |
| Machine ID | machine_id | Require MC- followed by three ASCII digits. |
| Product ID | product_id | Require PRD- followed by three ASCII digits. |
| Production Status | production_status | Require Completed, Rejected or Downtime after normalization. |
| Cycle Time | cycle_time | Use nullable Float64. Reject nonnumeric, nonfinite and negative values. Missing duration is critical for Completed or Rejected and a warning during Downtime. Accept zero during Downtime. Warn on zero during attempts and positive values during Downtime. |
| Defect Count | defect_count | Require a nonnegative integer representable as Int64. Preserve negative integers, including −1, as provisional quality errors. |
| Temperature | temperature | Use nullable Float64. Flag missing readings for review. Nonnumeric and nonfinite readings are critical. No physical bounds are assumed. |

An unknown status is critical. Status-dependent checks wait for a recognized
status. There is no equipment or product catalog for checking membership.
Timestamp gaps remain a dataset-level investigation until a cadence is agreed.

<a id="en-4"></a>

## Interpreting the report

The errors and warnings dictionaries map triggered rule names to source rows.
Multiple rules may identify the same row. The report counts each row once
in the most severe group. The original count includes all rows before cleaning.

| Sample result | Records | Interpretation |
|---|---:|---|
| original_records | 2,500 | All input rows |
| invalid_records | 11 | At least one critical error |
| valid_records | 2,489 | No critical error, including warnings |
| warning_only_records | 13 | Warnings without critical errors |
| clean_records | 2,476 | No issues, equivalent to the EDA valid group |
| duplicate_records | 1 | Later exact copies, already included in the totals |

The is_valid flag describes overall data quality. Check the specific fields
needed by each downstream task. A missing temperature can prevent model
scoring without affecting a defect count. No imputation or filtering occurs.

**Error Percentage** counts unique rows with at least one critical validation error, a blank in any of the seven input columns (including Downtime), or an extreme temperature. The batch uses finite readings and linear quartiles. With Q1 = 41.10, Q3 = 48.70 and IQR = 7.60, the outer fences Q1 − 3 × IQR and Q3 + 3 × IQR are 18.30 and 71.50. Only readings strictly outside count. Skip this rule for zero or undefined IQR. These are exploratory limits, not equipment tolerances. The 1.5 × IQR warnings, duplicate status, positive defects and Isolation Forest flags alone do not qualify.

The sample has 11 critical rows, three additional missing temperatures, one additional missing downtime duration and two additional readings of 145. The union gives **17 / 2,500 = 0.68%**. The batch fixes `has_data_error` before filtering. Divide its sum by the selected or grouped event count and multiply by 100. An empty denominator gives null. The separate `is_valid` flag continues to govern critical validation and model eligibility.

**Records with defects.** The criterion is
`Defect Count > 0`, including Completed events. Rejection alone is not a data
quality error. Phase 3 does not calculate a production error rate.

**Potential anomalies.** Recompute the exploratory 1.5 × IQR fences per
batch using available finite values, including downtime zeros and negative
cycles as in the [exploratory analysis](data_analysis.md). Warn only on
positive cycle outliers and temperature outliers. Skip undefined or zero
IQR. These global thresholds can reflect differences between machines and
are unstable in small batches. They are review aids, not physical limits
or model predictions. No readings are clipped.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**Fase 3 | Procesamiento y validación del CSV**

<a id="es-1"></a>

## Interfaz

Desde la raíz del repositorio con Pandas instalado, llama directamente a la función.

```python
from src.processing import process_data

data, report = process_data()  # Defaults to the repository sample
invalid = data.loc[~data["is_valid"]]
duplicates = data.loc[data["is_duplicate"]]
```

Una cadena o un Path opcional selecciona otro archivo. Las rutas relativas parten del directorio de trabajo. Se devuelve un DataFrame y un diccionario compatible con JSON sin escribir archivos. El [README](../README.md) muestra cómo guardar el informe bajo el directorio de salida ignorado.

<a id="es-2"></a>

## Tratamiento del archivo y los registros

1. Lee UTF-8 separado por comas con BOM opcional. El lector CSV comprueba encabezados y ancho antes de que Pandas pueda rellenar filas cortas o inferir un índice. Se hacen dos pasadas. Si falta el archivo se lanza FileNotFoundError. Otros errores de entrada o salida producen OSError. Un archivo vacío o con solo encabezado, UTF-8 inválido, CSV mal formado, anchos incorrectos, encabezados vacíos o duplicados o columnas obligatorias ausentes producen ValueError. Un fallo estructural detiene el lote para evitar desplazamientos o pérdidas silenciosas.
2. Carga cadenas y asigna al índice source_row el número lógico del registro desde 1, sin encabezado. Antes de normalizar compara todos los campos originales decodificados para detectar duplicados exactos. Solo marca las copias posteriores. Las columnas adicionales intervienen en la comparación y se omiten en la salida tipada.
3. Convierte encabezados a minúsculas y sustituye secuencias de espacios por guiones bajos. Recorta los valores. Antes de convertir cuenta como ausentes los campos vacíos o con solo espacios. Distingue textos literales como NA. Convierte los identificadores a mayúsculas y los estados a mayúscula inicial.
4. Conserva todos los registros en orden. Las conversiones fallidas producen valores tipados ausentes con un código de error separado. Los negativos siguen visibles. Usa source_row para recuperar el texto original de la entrada intacta.

<a id="es-3"></a>

## Reglas de validación

| Entrada obligatoria | Campo de salida | Reglas |
|---|---|---|
| Timestamp | timestamp | Fecha y hora válidas en formato YYYY-MM-DD HH:MM:SS. Sin inferir zona horaria. |
| Machine ID | machine_id | MC- seguido de tres dígitos ASCII. |
| Product ID | product_id | PRD- seguido de tres dígitos ASCII. |
| Production Status | production_status | Completed, Rejected o Downtime tras normalizar. |
| Cycle Time | cycle_time | Float64 anulable. Se rechazan valores no numéricos, no finitos o negativos. La ausencia es crítica en Completed o Rejected y advertencia en Downtime. Se acepta cero en Downtime. Se avisa si hay cero en intentos o tiempo positivo en Downtime. |
| Defect Count | defect_count | Entero no negativo representable como Int64. Los enteros negativos, incluido −1, permanecen como errores provisionales de calidad. |
| Temperature | temperature | Float64 anulable. Las ausencias se revisan. Los datos no numéricos o no finitos son críticos. No se presuponen límites físicos. |

Un estado desconocido es crítico. Las comprobaciones dependientes del estado requieren uno reconocido. No hay catálogo de equipos ni productos para comprobar pertenencia. Los saltos temporales se investigan a nivel del conjunto hasta acordar una frecuencia.

<a id="es-4"></a>

## Interpretación del informe

Los diccionarios errors y warnings asocian las reglas activadas con filas de origen. Varias reglas pueden identificar una fila. El informe cuenta cada fila una vez según la mayor gravedad. El conteo original incluye todas las filas antes de limpiar.

| Resultado de la muestra | Registros | Interpretación |
|---|---:|---|
| original_records | 2,500 | Todas las filas de entrada |
| invalid_records | 11 | Al menos un error crítico |
| valid_records | 2,489 | Sin error crítico, incluidas advertencias |
| warning_only_records | 13 | Advertencias sin errores críticos |
| clean_records | 2,476 | Sin incidencias, equivalentes al grupo válido del análisis exploratorio |
| duplicate_records | 1 | Copias exactas posteriores ya incluidas en los totales |

is_valid describe la calidad global. Comprueba los campos específicos de cada tarea. Una temperatura ausente puede impedir la evaluación del modelo sin afectar al conteo de defectos. No se imputan valores ni se filtran filas.

**Error Percentage** cuenta filas únicas con algún error crítico de validación, un campo vacío en cualquiera de las siete columnas (incluso en Downtime) o temperatura extrema. El lote usa lecturas finitas y cuartiles lineales. Con Q1 = 41.10, Q3 = 48.70 e IQR = 7.60, los límites exteriores Q1 − 3 × IQR y Q3 + 3 × IQR son 18.30 y 71.50. Solo cuentan lecturas estrictamente fuera del intervalo. Se omite la regla con IQR cero o indefinido. Son límites exploratorios sin carácter de tolerancia física. Las advertencias a 1.5 × IQR, los duplicados, los defectos positivos y las alertas de Isolation Forest por sí solos no califican.

La muestra tiene 11 filas críticas, tres temperaturas ausentes adicionales, un tiempo de paro ausente adicional y dos lecturas adicionales de 145. La unión da **17 / 2,500 = 0.68%**. El lote fija `has_data_error` antes de filtrar. Divide su suma entre los eventos de la selección o grupo y multiplica por 100. Sin eventos la tasa es nula. La marca independiente `is_valid` sigue determinando la validación crítica y la elegibilidad del modelo.

**Registros con defectos.** El criterio es `Defect Count > 0`, incluso en Completed. Un rechazo por sí solo no es un problema de calidad del dato. La fase 3 no calcula la tasa de errores de producción.

**Posibles anomalías.** Se recalculan los límites exploratorios de 1.5 × IQR por lote con valores finitos disponibles, incluidos ceros de paros y ciclos negativos como en el [análisis exploratorio](data_analysis.md). Solo se avisa de ciclos positivos atípicos y temperaturas atípicas. Se omite el IQR indefinido o cero. Estos umbrales globales pueden reflejar diferencias entre máquinas y son inestables en lotes pequeños. Orientan la revisión sin establecer límites físicos o predicciones. No se recortan las lecturas.

[↑ Table of Contents · Índice](#contents)
