# Production Dashboard — Guía de uso

## Ayuda contextual

Pulsa la **i** junto al título de una tarjeta, gráfica, tabla o etapa técnica.
El panel explica en inglés qué representa el dato, cómo se calcula cuando
corresponde y qué filtros lo afectan. En las tablas, consulta la ayuda del
título para interpretar las columnas y su orden.

Con el teclado, usa Tab para llegar al botón y Enter o Espacio para abrirlo.
Cierra con Escape, con la × o pulsando fuera del panel. La consulta conserva
la selección y no vuelve a ejecutar el procesamiento.

## Manual de usuario

Abre **User Manual** desde el menú lateral.
Selecciona **Español** o **English**. El cambio de idioma conserva el capítulo y
solo afecta al manual. Usa el índice de 12 capítulos y **Volver al índice** para
alternar entre la explicación y la lista de temas.

El manual cubre la vista general, las métricas, los filtros, los estados, el
tiempo de ciclo, los defectos, el volumen, la tasa de errores, la calidad de
datos, las anomalías, las preguntas frecuentes y las limitaciones.

## Ejemplo de revisión

1. En **Production Overview**, elige una máquina y un intervalo de fechas.
   Pulsa **Apply Filters**. Ambos días están incluidos.
2. En **Defect Analysis**, compara la participación de la máquina en los
   defectos conocidos con la tasa de **Error Rate Analysis**. Un evento con
   cinco defectos suma cinco al total y uno a los registros con errores.
3. En **Machine Breakdown**, el volumen sigue los filtros. Las anomalías
   corresponden al lote completo. **Review** abre la tabla de anomalías de esa
   máquina sin volver a entrenar el modelo.
4. Consulta **Data Quality** para localizar valores desconocidos. Esta vista
   también muestra el lote completo. Una anomalía estadística por sí sola
   no demuestra una falla ni un defecto de producción.
5. Pulsa **Reset Filters** para volver a todos los eventos.

La [guía en inglés](README.md#contextual-help-and-user-manual) incluye el
comando para verificar la interacción en Chrome.
