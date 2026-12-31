// Shared definitions for production cards, group tables, plots and the English manual.
const filters = "Choose one or more machines, products and statuses. Values within a field match any selection. Different fields must all match. Apply Filters updates Production Overview. Reset Filters restores all rows.";
const dates = "Start and end dates include both days in source time. Either boundary excludes events without a usable Timestamp.";
const events = "Each CSV row is one recorded event. Counts include downtime, duplicates and rows with validation issues. They cannot establish how many good pieces were produced.";
const cycle = "Cycle Time is the recorded duration. Use nonnegative numeric values, including zero. Omit missing, unreadable or negative times. The CSV gives no unit.";
const mean = "Sum of eligible cycle times ÷ number of eligible times";
const active = "Only Completed and Rejected describe production attempts. Exclude Downtime and Unknown to compare attempts without idle periods.";
const assessment = "Use all statuses, including Downtime. Zero durations can lower this average.";
const defects = "Defect Count records how many defects were reported for an event. The CSV does not define individual fault types. Only nonnegative integers are known. Missing, invalid and negative counts cannot establish a quantity.";
const error = "An event with Defect Count > 0 counts as one record with defects, even with five defects. This describes production, independently of data validity.";
const defectRate = "100 × rows with Defect Count > 0 ÷ all rows in scope";
const rate = "100 × distinct rows with data errors ÷ all rows in scope";
const dataError = "Count a record once for any critical validation failure, blank in any of the seven fields (even during Downtime), or extreme Temperature. Positive defects and model flags alone do not qualify.";
const bounds = "Use the full batch’s finite temperatures. Outside Q1 − 3 × IQR to Q3 + 3 × IQR counts as extreme. Skip this check for zero or undefined IQR. Filters change the population, not the limits.";
const lower = "Unknown defect counts stay in the denominator. The defect record percentage is a lower bound (≥) when some counts are unknown. With no known counts the rate and sum are unavailable.";
const share = "100 × group defects ÷ total known defects in the selection";
const status = "Production Status labels events. Completed means reported complete, Rejected means a rejected attempt and Downtime indicates inactivity. Unknown covers missing or unrecognized statuses.";
const statusRate = "100 × rows with this status ÷ all filtered rows";
const ids = "Missing or malformed Machine ID becomes Unassigned. Missing or malformed Product ID becomes Unknown.";
const invalid = "Count each row once if any critical rule fails. Examples include an invalid Timestamp, malformed ID, unknown status, missing attempt duration or negative Defect Count. Other usable fields can still contribute to metrics.";
const numeric = "Count each event once for missing or invalid Temperature, missing or invalid Cycle Time, negative Cycle Time, or unknown Defect Count. A blank downtime cycle is allowed.";
const model = "Isolation Forest builds random trees. Unusual combinations typically need fewer splits to isolate. It explores multiple industrial measurements together without labeled failures.";
const fit = "Each machine trains and scores on the same batch using Cycle Time and Temperature only. Each forest uses 100 trees, 256 samples per tree, automatic contamination and seed 42.";
const eligible = "Score valid, nonduplicate Completed or Rejected rows with a machine, positive finite Cycle Time and finite Temperature. Each machine needs at least 256 eligible rows.";
const flag = "A negative decision score flags an unusual pattern. It can occur without defects. It does not establish a failure or identify its cause.";
const score = "Score is the signed decision margin relative to the machine’s threshold. Lower means more unusual. It is not a failure probability.";
const anomalyRate = "100 × detected anomalies ÷ evaluated records";
const excluded = "Apply the first matching reason in order: critical error, extra copy, non-production status, missing or unusable measurement, insufficient machine history. Unscored rows are neither normal nor anomalous.";
const selection = "Applied machine, product, date and status filters define the population. With no filters, use the full batch.";
const batch = "Full CSV batch. Production filters do not change this result.";
const detection = batch + " Filters never retrain the model.";
const record = (definition, formula, interpretation, scope = selection) =>
  ({definition, formula, interpretation, scope});
const quality = (definition, interpretation, formula) => record(definition, formula, interpretation, batch);
const ml = (definition, interpretation, formula) => record(definition, formula, interpretation, detection);
const tech = definition => ({definition});
const avg = record(cycle, mean, assessment);
const activeAvg = record(cycle, mean, active);
const errors = record(dataError, rate, bounds);
const unknown = record("Events without a usable Defect Count. This includes −1, which cannot be interpreted as zero.", "All events − known counts", lower);
const total = record(defects, "Sum of valid Defect Count values", "An event may contribute several defects. Unknown counts can make the total incomplete.");
const barAxes = "Machines run along X and counts along Y. On small phones these axes swap.";
const palette = "Legend colors distinguish products. Gray marks missing or invalid IDs.";
const groupOrder = "Rows follow identifier order. Paired rows list observed machine and product combinations.";
const forest = ml(model, fit + " " + flag);
export const topics = {
  "Global filters": record(filters, null, dates + " " + ids),
  "Total Input Records": record(events, "Count selected rows, excluding the CSV header", ids),
  "Batch input": quality(events, "Use this count to reconcile valid and invalid records.", "Valid + invalid rows"),
  "Average Cycle Time": avg, "Assessment average": avg,
  "Active Average Cycle Time": activeAvg,
  "All cycles used": record(cycle, "Count usable Cycle Time values", assessment),
  "Active cycles used": record(cycle, "Count usable attempt durations", active),
  "Total Defects": total,
  "Error Percentage": errors,
  "Defect Record Percentage by Machine and Product": record("Machine rows and product columns follow ID order. Each cell shows the defect record percentage and event count n. Deeper red indicates higher percentages.", defectRate, lower),
  "Records with data errors": errors,
  "Selected events": record(events, "Count selected rows", "This is the denominator of Error Percentage."),
  "Defect Count": record(error, "Count rows with Defect Count > 0. Secondary percentage = " + defectRate, lower),
  "Defect Record Percentage": record(error, defectRate, lower),
  "Records with defects": record(error, "Count rows with Defect Count > 0", "Compare this count with Total Defects to distinguish affected events from individual defects."),
  "Known counts": record(defects, "Count rows with a usable Defect Count", "Zero is a known count. Compare with all events to assess coverage."),
  "Unknown counts": unknown,
  "Invalid or Missing Numeric Data": record(numeric, "100 × affected events ÷ selected events", "This includes warnings and critical issues. It measures data completeness and validity."),
  "Affected records": record(numeric, "Count distinct affected rows", "A row with two numeric issues counts once."),
  "Critical validation errors": record(invalid, "100 × invalid rows ÷ selected events", "A production defect alone does not invalidate a row."),
  "Allowed missing downtime cycles": record("Count Downtime events with blank Cycle Time.", null, "These warnings do not add a numeric issue for duration. A blank contributes no time to either average."),
  "Production Status Distribution": record(status, statusRate, "Ring size shows event share without axes. Green is Completed, red Rejected, amber Downtime and gray Unknown."),
  "Status Summary": record(status, statusRate, "Read Status, event count and Share in the fixed order above, including zero-count categories."),
  "Completed": record("Count selected rows labeled Completed in Production Status.", statusRate, "The event was reported complete. Its status alone cannot confirm a defect-free piece."),
  "Rejected": record("Count selected rows labeled Rejected in Production Status.", statusRate, "These are production attempts. The defect record percentage separately checks Defect Count > 0."),
  "Downtime": record("Count selected rows labeled Downtime in Production Status.", statusRate, "These events indicate inactivity. Their share counts rows, not elapsed time."),
  "Unknown": record("Count selected rows whose Production Status is blank or unrecognized.", statusRate, "These rows remain in volume and are excluded from active cycles. Unassigned refers to a machine ID."),
  "Production Count by Machine": record(events, "Count rows per Machine ID", barAxes + " Cyan shows event volume, gray Unassigned. Switch between ID and descending count to compare workloads."),
  "Products by Machine": record(events, "Count rows for each Machine ID and Product ID pair", "X shows machines and Y shows stacked event counts. Each stack totals one machine. " + palette),
  "Production Matrix": record("Rows are machines, columns are products, both in ID order. Each cell counts matching events.", "Overall sums each row. All machines sums each column.", ids + " Zero means no matching events."),
  "Machine Breakdown": record("In ID order, compare Machine ID and selected production records. Full batch anomalies counts negative model scores for that machine.", null, "Review opens the machine’s flagged rows. A dash means no model result. Do not divide batch flags by filtered volume.", "Mixed scope. Only production counts and the machines shown follow production filters."),
  "Active Cycle Time by Machine and Product": record(cycle, mean, active + " X shows machines and Y the mean for each product within that machine. " + palette),
  "Defect Pareto by Machine": record("X ranks machines by descending known defects. Cyan bars use the left count axis, gray means Unassigned. The amber line uses the right percentage axis.", "100 × running defect sum ÷ filtered known defects", "Look for machines contributing most defects. Groups without known counts are omitted. A zero total has no cumulative share."),
  "Error Rate by Machine and Product": record("Machine rows and product columns follow ID order. Each cell displays its own error rate and event count n. Deeper red indicates a higher rate.", rate, "Overall and All machines use pooled rows. " + dataError),
  "Valid Records": quality("Rows without critical validation errors, including warning-only rows.", "A valid row can still contain production defects or an unusual measurement.", "Input records − invalid records"),
  "Invalid Records": quality(invalid, "Expand Critical Validation Errors for source rows."),
  "Duplicate Records": quality("Count exact repeated input rows after the first occurrence, before normalization.", "Additional copies contribute to production metrics but receive no model score."),
  "Metric Coverage": quality("Compare usable cycle durations with all events. Unknown defect counts limit totals. Positive counts measure affected events. Negative model scores identify unusual combinations.", "These categories can overlap. Data quality checks assess the input, positive counts identify production defects and anomalies describe statistical patterns."),
  "Missing Values by Field": quality("Count blank or missing entries per CSV column after trimming whitespace.", "One event may appear under multiple fields. A present but unparseable value is an invalid value."),
  "Critical Validation Errors": quality(invalid, "Expand a rule to see one-based data row numbers. Rule counts may overlap."),
  "Warnings": quality("Review duplicate rows, missing temperatures, blank downtime durations, unexpected zero or positive cycles and unusual measurements.", "Warnings alone preserve validity. Expand each rule for row numbers. A row can have several warnings."),
  "Excluded from Detection": ml(excluded, "Expand a reason to locate the original data rows."),
  "Processing Steps": quality("Read the transformations in execution order, from header normalization to typed measurements.", "Source row numbers start at 1 after the header. Processing retains all events."),
  "Evaluated Records": ml(eligible, fit, "Normal records + detected anomalies"),
  "Excluded Records": ml(excluded, "See Data Quality for the affected rows.", "Input records − evaluated records"),
  "Detected Anomalies": ml(flag, model + " " + fit, "Count evaluated records with score < 0"),
  "Anomaly Percentage": ml(flag, "Excluded rows do not enter the denominator. No evaluated rows means no rate.", anomalyRate),
  "Anomalies · Full batch": ml("This ring has no axes. Cyan represents normal observations and red represents flags. The center shows the flagged share.", flag + " " + excluded, anomalyRate),
  "Anomalies by Machine": ml("Red bars count negative decision scores per Machine ID. " + barAxes, "Compare counts with evaluated volume before interpreting differences."),
  "Normal vs. Anomalous Records": ml("Each evaluated row plots Cycle Time on X and Temperature on Y. Red triangles indicate flags, cyan circles normal results.", "Hover for machine, row and score. Units are unspecified. " + score),
  "Anomaly Score Distribution": ml(score, "X gives the inclusive lower bound of each 0.025-wide interval. Y counts rows across machines. Red bins are negative and cyan bins start at zero or above."),
  "Detected Anomalies table": ml("Record is the data row number after the header. Machine ID identifies the model. Cycle time and Temperature are inputs. Defects and Status supply context. " + score, "The local machine selector narrows this table only. Sort by score either way, breaking ties by ascending row number. Pages contain up to ten flags."),
  "Isolation Forest": forest,
  "Data Processing Flow": tech("Follow the numbered stages from the CSV through batch computation to read-only views. Refresh reads published data without recalculating the batch."),
  "CSV input": tech(events + " The first data row is record 1."),
  "Data processing & validation": tech(invalid + " " + ids),
  "Production analytics": tech(events + " " + error + " " + dataError),
  "JSON results": tech("The public report holds batch metrics, quality and scores. Filtered views require a matching private event snapshot. A missing or inconsistent pair can make detailed analysis unavailable."),
  "FastAPI": tech("Health reports service availability. A healthy service can still lack a valid report. Refresh after the batch files are restored."),
  "Dashboard": tech(filters + " " + dates),
  "Production Dashboard": tech("Use Production Overview for selections, Data Quality to check coverage and Anomaly Detection to review unusual events. Refresh reloads published results."),
  "REST API": tech("Open a GET link for JSON. Health checks the service. Filter options list observed values. Analytics accepts repeated IDs and statuses plus inclusive dates. Report routes return full-batch data."),
  "Validation & Testing": tech("Tests compare batch values with independent CSV calculations. Browser checks cover interaction and rendering. Passing checks cannot establish predictive accuracy."),
  "Known Limitations": tech("The CSV supplies neither physical units nor verified failure labels. " + lower + " " + flag),
};

const fields = {
  volume: record(events, "Production share = 100 × group events ÷ selected events", ids),
  cycles: record(cycle, mean, active + " Cycles used is the denominator for each group."),
  defects: record(defects, share, "Defects sum known counts. Known and Unknown count usable and omitted values. Defect records count positive rows. " + defectRate + ". Share measures contribution to total defects. A zero total has no shares."),
  errors: record(dataError, rate, "Data errors count distinct affected rows. Events gives the group denominator. " + bounds),
};
for (const [view, topic] of Object.entries(fields)) {
  for (const group of ["Machine", "Product", "Machine and Product"]) {
    topics[view + "/" + group] = {...topic, definition: "Group by " + group + ". " + topic.definition,
      interpretation: topic.interpretation + " " + groupOrder};
  }
}
for (const [name, topic] of [["Active Cycle Time",activeAvg],["Defects",total],["Error Rate (%)",errors],
  ["Defect Record Percentage",topics["Defect Record Percentage"]]]) {
  for (const group of ["Machine", "Product"]) {
    const horizontal = group === "Machine" && name !== "Defects";
    const axes = horizontal ? "Y lists machines and X shows " : "X lists " + group.toLowerCase() + " IDs and Y shows ";
    topics[name + " by " + group] = {...topic, interpretation: axes + name.toLowerCase() +
      " per group. Cyan bars compare groups. Gray identifies unknown IDs. " + topic.interpretation};
  }
}

// Each chapter pairs the English guide with its Spanish counterpart.
export const chapters = [
  [["Dashboard Overview", events, "Start with Production Overview. Open an information button for the calculation. Use Refresh to read the latest published batch."],
   ["Vista general del dashboard", "Cada fila del CSV representa un evento. Incluye paros, duplicados y registros con incidencias. El total no indica cuántas piezas buenas se produjeron.", "Empieza en Production Overview. Pulsa la i para consultar el cálculo y Refresh para leer el último lote publicado."]],
  [["Understanding Production Metrics", "Total Input Records counts events. Average Cycle Time uses available durations. Total Defects adds known counts. Defect Count counts rows with defects and shows their percentage. Error Percentage measures data quality.", "Five defects in one valid row add five defects, one affected record and zero data errors."],
   ["Métricas de producción", "Las tarjetas muestran eventos, duración media, suma de defectos conocidos, registros con defectos y porcentaje de registros con errores de datos.", "Cinco defectos en una fila sin problemas de datos suman cinco defectos, un registro afectado y cero errores de datos."]],
  [["Using Global Filters", filters, dates, "For example, select two machines and a product to see that product on either machine. Quality and detection stay on the full batch."],
   ["Uso de los filtros globales", "Elige máquinas, productos, estados y fechas. Apply Filters actualiza la vista de producción. Reset Filters recupera todas las filas. Las fechas incluyen ambos días según el reloj de origen y excluyen filas sin fecha válida.", "Por ejemplo, selecciona dos máquinas y un producto para ver ese producto en cualquiera de las dos. Calidad y anomalías conservan el lote completo."]],
  [["Understanding Production Status", status, statusRate, "Select Production Status. Selecting only Rejected makes its share 100% whenever rows match."],
   ["Estados de producción", "Completed indica finalización declarada, Rejected un intento rechazado y Downtime un paro. Unknown agrupa estados ausentes o desconocidos.", "Porcentaje = 100 × registros del estado ÷ registros filtrados. Si filtras solo Rejected y hay eventos, su participación será del 100 %."]],
  [["Cycle Time Analysis", cycle, mean, assessment, active, "Compare the counts used before comparing averages."],
   ["Análisis del tiempo de ciclo", "Promedio = suma de tiempos elegibles ÷ cantidad de tiempos elegibles. Se aceptan ceros y se omiten tiempos ausentes, inválidos o negativos. El CSV no especifica la unidad.", "La media general incluye todos los estados. La activa usa solo Completed y Rejected para comparar intentos sin paros. Compara primero cuántos tiempos utiliza cada media."]],
  [["Defect Analysis", defects, share, error, defectRate, lower, "Use the Pareto line to see how much of the known total comes from the leading machines. A large share may reflect high volume."],
   ["Análisis de defectos", "Suma los valores enteros no negativos de Defect Count. Un valor ausente, inválido o negativo es desconocido. El CSV no define tipos de defecto.", "Participación = 100 × defectos del grupo ÷ defectos conocidos de la selección. La línea de Pareto acumula esa participación. Una máquina de alto volumen puede aportar muchos defectos aunque su porcentaje de filas con defectos sea bajo. Ese porcentaje es 100 × filas con Defect Count > 0 ÷ filas seleccionadas. Los desconocidos siguen en el denominador. Sin conteos conocidos la suma y la tasa no están disponibles."]],
  [["Production Volume Analysis", "Select Production Volume. Read the matrix by machine row and product column. A cell counts matching events. Production share divides group events by selected events and multiplies by 100.", ids],
   ["Volumen de producción", "En Production Volume, cruza la fila de la máquina con la columna del producto para contar eventos. Participación = 100 × eventos del grupo ÷ eventos seleccionados.", "Unassigned agrupa máquinas sin identificador válido. Unknown agrupa productos sin identificador válido."]],
  [["Error Rate Analysis", dataError, rate, bounds, "For example, 17 of 2,500 events have data errors (0.68%). Select MC-001 to see 3 of 312 (0.96%). The matrix uses each machine and product pair as its own denominator."],
   ["Tasa de errores", "Porcentaje = 100 × filas con errores de datos ÷ filas de la selección o grupo. Cada fila cuenta una vez por fallos críticos, cualquier campo ausente (también en paros) o temperatura extrema. Los defectos y alertas por sí solos no cuentan.", "Los límites del lote son Q1 − 3 × IQR y Q3 + 3 × IQR de temperaturas finitas. Se omite esta regla con IQR cero o indefinido. Los filtros conservan los límites.", "Hay 17 de 2,500 (0.68%). Selecciona MC-001 para ver 3 de 312 (0.96%). Cada par máquina-producto tiene su propio denominador."]],
  [["Data Quality", invalid, "Valid rows have no critical errors. Warnings may overlap. Expand a rule to find source rows. Metric Coverage shows which measurements contribute. Missing fields are blank, invalid values fail conversion or a rule. Extra copies remain in volume."],
   ["Calidad de datos", "Una fila es inválida si falla alguna regla crítica, por ejemplo una fecha ilegible. Las advertencias por sí solas permiten que la fila siga siendo válida. Un valor ausente está vacío y uno inválido incumple una regla.", "Abre una regla para ver las filas originales. Metric Coverage muestra qué mediciones se utilizaron. Las copias duplicadas cuentan en el volumen. Un defecto de producción no implica un dato incorrecto."]],
  [["Anomaly Detection", model, fit, eligible, excluded, anomalyRate, score, flag, "Use Review to inspect a machine’s flags without retraining."],
   ["Detección de anomalías", "Isolation Forest detecta combinaciones inusuales sin etiquetas. Los casos que requieren menos divisiones aleatorias suelen ser más atípicos. Cada máquina usa tiempo de ciclo y temperatura del mismo lote para entrenar y evaluar, con 100 árboles, 256 muestras por árbol, umbral automático y semilla 42.", "Se requieren 256 intentos válidos por máquina, sin copias adicionales, con tiempo positivo y temperatura disponible. Se excluyen paros y mediciones no utilizables. Los excluidos no se clasifican como normales.", "Porcentaje = 100 × anomalías ÷ registros evaluados. Una puntuación negativa indica un patrón atípico. No es probabilidad de falla ni demuestra defectos o causas. Review permite revisar una máquina sin reentrenar."]],
  [["Frequently Asked Questions", "Why did the ring stay the same? It shows all evaluated rows in the batch, even when you filter production.", "Why is a value missing? A dash can mean there were no eligible observations or no denominator. Check coverage before assuming zero."],
   ["Preguntas frecuentes", "¿Por qué no cambia el anillo? Representa todos los eventos evaluados del lote aunque filtres producción.", "¿Qué significa un guion? Puede faltar una medición elegible o un denominador. Revisa la cobertura antes de asumir que vale cero."]],
  [["Known Limitations", topics["Known Limitations"].definition, "The model scores its training batch. Future detection performance is unknown."],
   ["Limitaciones conocidas", "No se conocen las unidades físicas ni existen etiquetas de fallas verificadas. Los conteos desconocidos limitan los resultados de defectos y errores. El modelo evalúa el lote de entrenamiento y no permite estimar su rendimiento futuro."]],
];
