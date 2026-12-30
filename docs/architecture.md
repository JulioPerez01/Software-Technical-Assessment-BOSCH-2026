# Arquitectura de Manufacturing Intelligence Dashboard

La fase 1 define las responsabilidades de cada módulo. El diagrama muestra el flujo previsto.

```mermaid
flowchart TD
    CSV["data/sample_data.csv"] --> Processing["processing.py"]
    Pipeline["pipeline.py"] -. coordina .-> Processing
    Processing -->|Registros validados| Analytics["analytics.py"]
    Processing -->|Registros validados| Detection["anomaly_detection.py"]
    Analytics -->|Métricas| Pipeline
    Detection -->|Registros señalados| Pipeline
    Pipeline -->|Escritura| JSON["output/results.json"]
    JSON -->|Lectura| API["api.py · FastAPI"]
    Main["main.py · Punto de entrada de Uvicorn"] --> API
    Schemas["schemas.py · Pydantic"] -->|Validación de respuestas| API
    API -->|HTML, CSS y JavaScript| Browser["Navegador"]
    Browser -->|Fetch mediante api.js| API
    API -->|Respuesta JSON| Dashboard["dashboard.js"]
    Dashboard --> Charts["charts.js · Chart.js"]
```

## Procesamiento por lotes

El flujo de procesamiento cargará el CSV mediante `processing.py` y enviará
los registros validados a dos módulos independientes. Antes de limpiar los datos,
guardará el número original de filas para poder medir el volumen de entrada.

- `analytics.py` calculará el número de registros de entrada, el tiempo de ciclo
  promedio, la suma de `Defect Count`, el conteo de producción por máquina y el
  porcentaje de registros con errores.
- `anomaly_detection.py` preparará las variables y usará Isolation Forest para
  identificar observaciones inusuales. Las alertas del modelo se mantendrán
  separadas de los errores registrados.

El flujo combinará ambos resultados en `output/results.json` y actualizará
el archivo con cada ejecución por lotes. Así, el entrenamiento del modelo
será independiente de las solicitudes HTTP.

## Aplicación web

Uvicorn cargará la aplicación mediante `main.py`. FastAPI servirá la interfaz
web y los endpoints REST desde el mismo origen. Los endpoints leerán el
informe más reciente y validarán las respuestas con los esquemas de `schemas.py`.

En el navegador, `api.js` gestionará las solicitudes mediante Fetch.
`dashboard.js` gestionará las interacciones y enviará los datos de las gráficas
a `charts.js`. Los archivos HTML y CSS definirán la distribución y la presentación.

## Verificación y cuestiones pendientes

Las pruebas con Pytest cubrirán la validación del CSV, el cálculo de métricas,
la preparación de variables, la detección de anomalías y las respuestas de la API.
Las pruebas de la API usarán un informe independiente para poder ejecutarse
sin entrenar el modelo.

El CSV proporcionado contiene las columnas `Timestamp`, `Machine ID`, `Product ID`,
`Cycle Time`, `Production Status`, `Defect Count` y `Temperature`. Antes de implementar
los cálculos, hay que confirmar las unidades del tiempo de ciclo, qué estados
indican errores y cómo afectan las filas inválidas a los denominadores de las
métricas. Quedan pendientes la selección de variables y la configuración del modelo.
