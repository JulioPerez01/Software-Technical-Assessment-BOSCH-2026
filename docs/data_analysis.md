# Manufacturing Dashboard | Análisis exploratorio de datos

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
