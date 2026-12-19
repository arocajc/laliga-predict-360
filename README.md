# LaLiga Predict 360 V3 PRO

Aplicación PWA y motor Python reproducible. Instantánea validada 19/12/2026, 162 resultados, 218 pendientes, 380 pares únicos. 250.000 simulaciones; 27 ajustes de Poisson/Dixon-Coles con remuestreo de parámetros y ponderaciones fijas. El prior de ataque/defensa utiliza los goles de la temporada anterior de los clubes que coinciden (17 en esta instantánea). No usa xG inventados ni modifica pronósticos por bajas sin validación.

## Uso local
Abra `index.html` en un navegador; el HTML independiente adjunto funciona sin servidor. Instalar como PWA requiere publicación HTTPS. No es una aplicación de App Store.

## Reproducir
`python -m pip install -r requirements.txt`

`python history.py` (usa los CSV completos incluidos; 760 encuentros, evaluación temporal 633)

`python prior_test.py` (comparación retrospectiva del prior; los agregados 2023/24 se incluyen en el código)

`python rebuild.py` (250.000 simulaciones; variable SIMULATIONS para pruebas de desarrollo)

`python -m unittest test_engine.py`

`python archive.py && python package.py && node smoke.js`

Los CSV 2024/25 y 2025/26 fueron reconstruidos de los resultados publicados por Football Edge Lab, contrastando puntos, PJ, GF y GC de cada equipo con la clasificación final publicada; la tabla de 2025/26 está en la memoria RFEF, página 115. CSV en formato compatible con Football-Data. Ver `history_report.json`, `prior_report.json`, `previous_season.json`. La comparación de cuotas de mercado requiere CSV con columnas reales; no está calculada en el paquete. La selección de la V3 usa retrospectivamente estas temporadas y la ventana 2026/27 ya examinada; no es una validación prospectiva independiente. No hay certificación de superioridad frente a modelos comerciales.

## Publicación y actualización
1. Crear un repositorio GitHub bajo una cuenta con permisos, cargar este directorio (incluida `.github`), habilitar GitHub Pages con fuente GitHub Actions y permisos de escritura del workflow. Revisar términos y licencias de redistribución de proveedores antes de publicar datos.
2. En Settings > Secrets and variables > Actions, guardar `FOOTBALL_DATA_TOKEN` (API football-data.org). Para publicar el snapshot incluido sin actualizar, ejecutar manualmente workflow con `refresh=false`.
3. Opcional `API_FOOTBALL_KEY` para consultar xG, lesiones/bajas, alineaciones confirmadas, últimos onces observados y valoraciones recientes de jugadores. Cobertura depende del proveedor. Datos informativos, no ajuste de pronósticos. No publicar secretos; no se incluyen en el HTML.
4. Workflow consulta dos veces por hora (minutos 17 y 47; ejecución real sujeta a GitHub), valida calendario y tabla, recalcula, guarda archivo histórico y publica PWA. Si no se puede validar, se conserva la publicación anterior. Los cambios de temporada requieren revisión de clubes, prior, reglas, licencias y parámetros; no se promete adaptación automática sin supervisión. Con menos de 60 resultados el motor se bloquea por diseño.
5. En iPhone, abrir URL HTTPS con Safari > Compartir > Añadir a pantalla de inicio. En Chrome/Edge, instalar desde el menú si está disponible.

## Límites
- No hay credenciales de API ni alojamiento conectado en la entrega; no se ha probado la llamada externa en producción.
- Resultados simulados, no certezas. Error muestral máximo aproximado ±0,20 puntos porcentuales al 95%; no incluye incertidumbre del modelo. Redondeos a cero no implican imposibilidad.
- Desempates por minitabla de puntos/diferencia directa y diferencia global; casos especiales de desempate no resueltos aleatorizados. Certificado conservador de permanencia por puntos: al menos tres equipos ya no pueden alcanzar los puntos actuales. La jornada simulada puede ser posterior a la salvación matemática exacta. Plazas UEFA por escenarios, sin simular Copa ni coeficiente UEFA.
- Las valoraciones de jugadores, bajas y xG requieren cobertura histórica con sello temporal y comparación fuera de muestra antes de usarlos en el motor.
- Se han probado invariantes del motor y renderizado de 12 pestañas vía Node, no instalación real en iPhone ni despliegue remoto.

## V4: mercado, xG y actualización PWA
- `public_reference.json`: 10 comparaciones prepartido (fuente secundaria fechada), xG/xGA/xPts de 20 clubes contrastados con PJ, puntos y goles. Sin alterar el motor ni afirmar precisión frente al mercado. Revisar licencias antes de redistribuir.
- `market_audit.py`: evaluación pareada de probabilidades congeladas cuando los resultados están disponibles. `market_refresh.py`: conector opcional The Odds API (secreto `ODDS_API_KEY`); requiere hora oficial y 2 fuentes completas como mínimo, no sobrescribe una captura previa. La ejecución externa no está verificada; controla el consumo y límites de la cuenta antes de habilitar una consulta cada 30 minutos. No hay suscripciones contratadas.
- Tras `python package.py` ejecutar `python add_v4.py && node smoke.js`. No ejecutar `public_reference.py` sobre una nueva instantánea: es el constructor reproducible de la fotografía inicial.
- PWA HTTPS: `version.json` y service worker con navegación de red preferente, copia offline de última versión y aviso en primer plano cada minuto cuando hay una nueva versión. No interrumpe el simulador ni promete tareas de fondo en iOS. Los resultados se actualizan en servidor, no en el teléfono cerrado.
- La tarea de ChatGPT es independiente del alojamiento. Para actualización autónoma del sitio deben conectarse repositorio/hosting y secretos de datos; no se han configurado desde este entorno.
