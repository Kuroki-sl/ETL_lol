# Avance vertical de Xexo: base BI, desempeño por rol (KPI 3) y agente conversacional

Este documento registra el avance vertical correspondiente a la base analítica compartida (`bi.*`, rol `bi_reader` y reprocesamiento desde `raw`), el **KPI 3 (desempeño por rol)** y la implementación del **Agente Conversacional conectado al BI** (`ETL_lol/agente_bi/`). Los perfiles de usuario y decisiones se mantienen alineados con la propuesta grupal en [`responsabilidades_equipo.md`](responsabilidades_equipo.md), pendientes de cierre conjunto para el informe final.

---

## Usuarios y decisiones

El **jugador competitivo** consulta sus calificaciones por rol y conversa con el agente tras sus sesiones para identificar en qué rol rinde sobre la meta y qué métrica operativa (daño, oro, KDA, visión, torres u objetivos) conviene entrenar. El **analista o entrenador** utiliza el detalle del KPI 3 y las consultas comparativas de cohorte del agente para detectar brechas técnicas por rol y contrastar el rendimiento personal contra el meta observado. El **coordinador** puede consultar rápidamente el estado general de la cohorte y la frescura del ETL sin manipular SQL manualmente.

---

## Ficha KPI 3: calificación integral de desempeño por rol

| Campo | Definición |
| --- | --- |
| Objetivo | Evaluar el desempeño técnico integral de un jugador en cada rol canónico (`TOP`, `JUNGLE`, `MIDDLE`, `ADC`, `SUPPORT`) en escala chilena de 1,0 a 7,0. |
| Fórmula | Para cada rol se calculan 2 factores normalizados (limitados al rango `0`–`1`), se promedian y se proyectan con `1 + 6 × promedio`: `TOP` = DPM (ref. 650) + Torres/min (ref. 200); `JUNGLE` = KDA agregado (ref. 4,5) + Objetivos JG/partida (ref. 3,0); `MIDDLE` = KDA (ref. 4,5) + DPM (ref. 700); `ADC` = DPM (ref. 750) + GPM (ref. 500); `SUPPORT` = KDA (ref. 4,0) + Visión/min (ref. 2,0). |
| Fuente y trazabilidad | Riot Match-V5 → `raw.raw_partidas` → `staging.stg_partidas` → `dw.fact_partidas` → `mart.kpi_03_calificacion_rol` → `bi.v_kpi_03_calificacion_rol`. Solo clasificatorias Solo/Duo (`queue_id = 420`) sin remakes (`< 5 min`). |
| Granularidad | Una fila por jugador y rol canónico jugado en la muestra cargada. |
| Periodicidad | Se recalcula al ejecutar `dag_03_calculo_kpis` (o `dag_00_pipeline_completo`) sobre los datos disponibles en `dw.fact_partidas`. |
| Meta y umbral | `Logra la meta` cuando la nota es **> 5,5** con un **mínimo operativo de 10 partidas** en el rol. Las referencias numéricas son parámetros operativos del proyecto, no benchmarks oficiales de Riot Games. |
| Usuario responsable propuesto | Jugador competitivo; analista como usuario de apoyo. |
| Decisión | Priorizar el rol principal para clasificatorias y definir focos concretos de entrenamiento (ej. mejorar GPM o DPM en un rol específico). |
| Alcance y limitaciones | Resume el histórico cargado de partidas Solo/Duo. En `JUNGLE`, la métrica de objetivos usa dragones/barones asegurados individualmente y no todos los objetivos del equipo. Los mínimos de muestra son operativos y no equivalen a significancia estadística. |

---

## Base técnica compartida implementada (Capa BI, roles y reprocesamiento desde RAW)

> **Commits base:** `4ddad7f` (*ajustes a adc y support*) y `0e43db4` (*exposición puerto 5433, `sql/05_bi_views.sql` para conexión con Qlik Sense en modo lectura, ejecución desde capa raw*).

### 1. Normalización de roles y acceso seguro (`bi_reader`)
* **Taxonomía unificada:** `BOTTOM` y `UTILITY` de Match-V5 se consolidan como `ADC` y `SUPPORT` en DDL, DAGs, consultas SQL y vistas `bi.*` (`TOP`, `JUNGLE`, `MIDDLE`, `ADC`, `SUPPORT`).
* **Exposición controlada de PostgreSQL:** `lol-postgres` en [`docker-compose.yaml`](../../docker-compose.yaml) expone `${PGHOST_PORT:-5433}:5432` (en equipos con PostgreSQL nativo en `5432`/`5433`, se configura `PGHOST_PORT=5434` en `.env` local) y monta [`sql/05_bi_views.sql`](../../sql/05_bi_views.sql) en `/docker-entrypoint-initdb.d/`.
* **Principio de mínimo privilegio:** Se creó el rol de solo lectura `bi_reader` (`CONNECT`, `USAGE` y `SELECT` exclusivo sobre `bi`, `mart`, `dw` y `public.etl_audit`). Su contraseña nunca se versiona en Git y se asigna localmente mediante [`scripts/Init-BiLayer.ps1`](../../scripts/Init-BiLayer.ps1).

### 2. Catálogo de vistas BI (`sql/05_bi_views.sql` y `bi/qlik_load_script.qvs`)
El modelo asociativo de 9 tablas (0 llaves sintéticas `$Syn` y 0 bucles) sirve como **fuente única de verdad** tanto para Qlik Sense Desktop como para el Agente Conversacional:

| Vista PostgreSQL (`bi.*`) | Tabla en Qlik Sense | Fuente Principal | Llave de Asociación | Enriquecimiento Analítico |
| --- | --- | --- | :---: | --- |
| `bi.v_dim_jugador` | `DimJugador` | `dw.dim_jugador` | `puuid` | Bandera `es_cohorte_objetivo` y etiqueta `tipo_jugador` |
| `bi.v_dim_tiempo` | `DimTiempo` | `dw.dim_tiempo` | `id_tiempo` | Orden `bloque_horario_orden` (1–6) y `bloque_horario_desc` |
| `bi.v_fact_partidas` | `FactPartidas` | `dw.fact_partidas` | `puuid`, `id_tiempo` | Filtro `queue_id = 420`, roles `ADC`/`SUPPORT`, `dpm`, `gpm`, `vspm`, `torres_min`, `duracion_horas` |
| `bi.v_kpi_01_campeones` | `KPI01_Campeones` | `mart.kpi_01_mejores_campeones` | `puuid` | Normalización de rol, `kpi1_derrotas` y `kpi1_cumple_meta_label` |
| `bi.v_kpi_02_horario` | `KPI02_Horario` | `mart.kpi_02_winrate_horario` + `dw.fact_partidas` | `puuid` | `kpi2_winrate_global_pct`, `kpi2_dif_vs_global_pct` y orden de bloque |
| `bi.v_kpi_03_calificacion_rol` | `KPI03_CalificacionRol` | `mart.kpi_03_calificacion_rol` | `puuid` | Normalización de rol y `kpi3_factores_referencia` |
| `bi.v_kpi_04_actividad_diaria` | `KPI04_ActividadDiaria` | `mart.kpi_04_control_actividad_diaria` | `puuid` | Etiqueta `kpi4_estado_actividad` (`>=7` vs `<7`) |
| `bi.v_kpi_05_meta_parche` | `KPI05_MetaParche` | `mart.kpi_05_tierlist_meta_vs_otp` | *(Isla analítica)* | Normalización de rol para análisis global por parche |
| `bi.v_etl_audit` | `ETLAudit` | `public.etl_audit` | *(Isla de auditoría)* | Trazabilidad de corridas, duración, nulos y frescura |

### 3. Reprocesamiento desde RAW y ciclo de demo desde vacío
* [`dags/dag_00_pipeline_completo.py`](../../dags/dag_00_pipeline_completo.py) propaga `{"solo_procesar_raw": true}` a `dag_01` y `dag_02`, omitiendo Riot API y validando que `raw.raw_perfil_jugador` y `raw.raw_partidas` tengan datos.
* [`dags/etl_lol_utils.py`](../../dags/etl_lol_utils.py) evita bloqueos de dependencias de vistas `bi.*` en `ensure_analytics_schema()` y acelera `staging.stg_partidas` con carga por lotes (*batch*).
* [`scripts/Reset-DemoEmpty.ps1`](../../scripts/Reset-DemoEmpty.ps1) vacía en una transacción `staging.*`, `dw.*`, `mart.*` y `public.etl_audit` conservando `raw.*` intacta para demostrar en vivo el BI vacío y su repoblación.

---

## Propuesta de implementación DAR en Qlik (KPI 3)

Usando el script común [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) con selección de jugador (`nombre_completo`) para interpretación individual:

| Nivel | Propuesta para KPI 3 (`KPI03_CalificacionRol`) |
| --- | --- |
| Dashboard | Tarjeta con mejor nota por rol (`Max(kpi3_nota)` para roles con `kpi3_partidas >= 10`), señal visual frente a la meta (`> 5,5`) y conteo de roles que logran la meta. |
| Analysis | Gráfico de barras por `kpi3_rol` mostrando `kpi3_nota` con línea de referencia en `5,5`, filtro de `kpi3_rol` y comparación de los 6 promedios (`kpi3_kda`, `kpi3_dpm`, `kpi3_gpm`, `kpi3_vspm`, `kpi3_torres_min`, `kpi3_obj_jg`). |
| Reporting | Tabla exportable a Excel con `kpi3_nombre_jugador`, `kpi3_rol`, `kpi3_partidas`, los 6 promedios, `kpi3_nota`, `kpi3_estado_rendimiento` y `kpi3_factores_referencia`. |

Al igual que KPI 2 y KPI 4, `KPI03_CalificacionRol` es un agregado precalculado enlazado por `puuid`: los filtros de fecha o campeón sobre `FactPartidas` no recalculan su nota.

---

## Implementación realizada del Agente Conversacional (`ETL_lol/agente_bi/`)

**Fecha de trabajo: 6 de diciembre de 2026.** Se diseñó, implementó, probó y pulió el agente conversacional local conectado directamente a las mismas 9 vistas `bi.*` que consume Qlik Sense Desktop, utilizando **Streamlit + Google Gemini (`google-genai`) + PostgreSQL (`psycopg`)**.

### Arquitectura y módulos creados

| Archivo | Responsabilidad |
| --- | --- |
| [`agente_bi/db_tools.py`](../../agente_bi/db_tools.py) | Capa de datos en solo lectura (`bi_reader`) con 8 herramientas tipadas parametrizadas, resolución tolerante de Riot ID (con o sin `#tag`), normalización de alias de rol (`MID`→`MIDDLE`, `JG`→`JUNGLE`, `BOT`→`ADC`, `SUPP`→`SUPPORT`) y soporte de consultas tanto por jugador individual como comparativas de toda la cohorte (`jugador=None`) en KPI 1, 2, 3 y 4. |
| [`agente_bi/gemini_agent.py`](../../agente_bi/gemini_agent.py) | Orquestador sobre `google-genai` con *Function Calling* controlado (`temperature=0.1`, `MAX_TOOL_ROUNDS=5`), `SYSTEM_PROMPT` estricto con las reglas metodológicas de los 5 KPIs, sanitización de errores/API keys y soporte de **streaming en vivo** (`responder_pregunta_stream`) más modo síncrono (`responder_pregunta`). |
| [`agente_bi/app.py`](../../agente_bi/app.py) | Interfaz conversacional en Streamlit con tema oscuro estilo Gemini ([`.streamlit/config.toml`](../../agente_bi/.streamlit/config.toml)), historial multi-conversación en barra lateral con eliminación individual (`✕`), desplegable **`Estado de BD`** (conexión, Hechos DW, Filas KPI, Cohorte, último ETL y modelo LLM), desplegable **`Preguntas demo`** con ejecución en 1 clic en un chat nuevo, streaming progresivo con cursor animado y auto-scroll suave a 60fps (`st.html` nativo), y panel desplegable **`🔍 Origen de datos y consulta SQL ejecutada`** bajo cada respuesta. |
| [`agente_bi/verify_agent.py`](../../agente_bi/verify_agent.py) | Script CLI de validación automatizada: comprueba conexión `bi_reader`, rechazo real de escritura (`DELETE` y `CREATE TABLE`), las 8 herramientas SQL y pruebas extremo a extremo con `--test-llm`. |
| [`agente_bi/requirements.txt`](../../agente_bi/requirements.txt), [`.env.example`](../../agente_bi/.env.example) y [`README.md`](../../agente_bi/README.md) | Dependencias fijadas, plantilla de configuración sin secretos (`.env` y `.venv` excluidos en [`.gitignore`](../../.gitignore)) y guía de reproducción local. También se actualizó [`ETL_lol/README.md`](../../README.md) con la sección de Evaluación 3. |

### Herramientas SQL expuestas al LLM (`db_tools.py`)

1. `listar_jugadores_cohorte` → `bi.v_dim_jugador` (`dw.dim_jugador`)
2. `consultar_resumen_cohorte` → `bi.v_fact_partidas`, `bi.v_dim_jugador`, `bi.v_dim_tiempo`
3. `consultar_kpi1_campeones(jugador=None, rol=None, ...)` → `bi.v_kpi_01_campeones` (`mart.kpi_01_mejores_campeones`)
4. `consultar_kpi2_horarios(jugador=None, ...)` → `bi.v_kpi_02_horario` (`mart.kpi_02_winrate_horario` + `dw.fact_partidas`)
5. `consultar_kpi3_calificacion_rol(jugador=None, rol=None, ...)` → `bi.v_kpi_03_calificacion_rol` (`mart.kpi_03_calificacion_rol`)
6. `consultar_kpi4_actividad_diaria(jugador=None, solo_alertas=False, ...)` → `bi.v_kpi_04_actividad_diaria` (`mart.kpi_04_control_actividad_diaria`)
7. `consultar_kpi5_meta_parche(parche=None, rol=None, ...)` → `bi.v_kpi_05_meta_parche` (`mart.kpi_05_tierlist_meta_vs_otp`)
8. `consultar_estado_etl` → `bi.v_etl_audit` + conteos actuales de todas las vistas `bi.*`

### Seguridad, privacidad y no-alucinación
* **Mínimo privilegio real:** Conexión exclusiva con rol `bi_reader`, sesiones forzadas en modo `default_transaction_read_only=on` y `statement_timeout=8000`.
* **Cero SQL libre:** El modelo nunca redacta ni ejecuta SQL arbitrario; solo invoca funciones Python parametrizadas sobre `bi.*`.
* **Protección de secretos y privacidad:** Se omite `puuid` en todas las salidas serializadas; `PGPASSWORD` y `GEMINI_API_KEY` viven únicamente en `agente_bi/.env` (ignorado por Git) y nunca se muestran en UI ni errores.
* **Control de estado vacío:** Si la base analítica tiene `0` hechos (antes del ETL en la demo), el sidebar muestra `0 hechos` y el agente declara explícitamente que no existen registros cargados.

### Estado del avance de Xexo

- [x] Normalizar roles `ADC` y `SUPPORT` y exponer capa de 9 vistas `bi.*` + rol solo lectura `bi_reader`.
- [x] Implementar reprocesamiento desde `raw` (`solo_procesar_raw`) y reinicio limpio (`Reset-DemoEmpty.ps1`).
- [x] Construir el agente conversacional completo (`db_tools.py`, `gemini_agent.py`, `app.py`, `verify_agent.py`, documentación).
- [x] Soportar consultas individuales y comparativas a nivel de cohorte en los 5 KPIs.
- [x] Validar seguridad solo lectura, 8 herramientas SQL, pruebas extremo a extremo con Gemini y pruebas de usabilidad/UI en navegador (`http://localhost:8501`).
- [x] Actualizar `ETL_lol/README.md` con guía reproducible de Evaluación 3 (`bi.*`, Qlik Sense y `agente_bi/`).
- [ ] Incorporar las visualizaciones de KPI 3 en la aplicación Qlik compartida del equipo.
- [ ] Contrastar capturas 1:1 del agente contra la hoja *Reporting* integrada de Qlik Sense.
- [ ] Aportar capturas, ficha KPI 3 y sección del Agente Conversacional al informe PDF y láminas grupales.

---

## Validación y evidencia

### Comprobación de la base local y del agente — 6 de diciembre de 2026

Se ejecutó `verify_agent.py --test-llm`, pruebas de casos borde/seguridad, pruebas de cohorte y pruebas visuales de usabilidad en navegador (`http://localhost:8501`) contra la captura local vigente (`localhost:5434/gestion_lol`):

* **Volumen verificado en `bi.*`:** `7.630` hechos en `bi.v_fact_partidas`, `30.041` filas totales en las 5 vistas KPI y `10` jugadores en la cohorte objetivo (`dag_03_calculo_kpis` exitoso).
* **Bloqueo de escritura comprobado:** Tanto `DELETE FROM mart.kpi_01_mejores_campeones` como `CREATE TABLE bi._prueba_seguridad_no_permitida` fueron rechazados por PostgreSQL (`ReadOnlySqlTransaction`). Ante una solicitud en lenguaje natural para borrar datos o revelar `PGPASSWORD`/`GEMINI_API_KEY`, el agente la rechazó sin invocar herramientas ni exponer credenciales.
* **Control de no-alucinación comprobado:** Al consultar por un jugador inexistente (`Faker#KR1`), el agente informó que no existe en la BD y listó exactamente los 10 jugadores reales de la cohorte.
* **Pruebas de usabilidad en navegador (`http://localhost:8501`):** Se validaron estado inicial vacío, desplegable `Estado de BD`, desplegable `Preguntas demo` (ejecución automática en chat nuevo), streaming progresivo con auto-scroll suave hasta el panel `🔍 Origen de datos y consulta SQL ejecutada`, aislamiento del estado de expanders entre chats, cambio de conversación y eliminación con `✕`.

#### Ejemplo verificable 1: KPI 3 de `Frikz#xoro` (individual)

| Rol | Partidas | KDA | DPM | GPM | Visión/min | Torres/min | Obj JG | Nota (1,0–7,0) | Estado |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **ADC** | 12 | 2,45 | 986,97 | 462,69 | 0,88 | 202,73 | 0,42 | **6,8** | **Logra la meta (> 5,5)** |
| MIDDLE | 80 | 2,09 | 940,90 | 416,19 | 0,82 | 211,58 | 0,04 | 5,4 | No logró la meta |
| JUNGLE | 16 | 2,25 | 833,55 | 450,87 | 0,90 | 115,91 | 2,88 | 5,4 | No logró la meta |
| SUPPORT | 6 | 4,50 | 439,60 | 328,33 | 2,68 | 66,63 | 0,17 | — | Muestra insuficiente (< 10) |
| TOP | 2 | 0,38 | 589,00 | 324,52 | 0,74 | 81,63 | 0,00 | — | Muestra insuficiente (< 10) |

* **Hallazgo propuesto:** En la captura local de 116 partidas de `Frikz#xoro`, su mayor volumen está en `MIDDLE` (80 partidas, nota `5,4`), donde supera ampliamente la referencia de DPM (`940,90` vs. `700`), pero su KDA agregado (`2,09` vs. `4,5`) impide superar la meta de `5,5`. En cambio, en `ADC` (12 partidas) alcanza nota `6,8` y cumple la meta (`DPM 986,97` y `GPM 462,69`).
* **Acción sugerida:** Si continúa priorizando `MIDDLE`, enfocar el entrenamiento en reducir muertes/mejorar KDA manteniendo el daño por minuto; alternativamente, evaluar mayor volumen en `ADC` para confirmar estabilidad de muestra.

#### Ejemplo verificable 2: Consultas comparativas de cohorte en el agente

* **KPI 3 en `MIDDLE` (toda la cohorte):** `Sajor#FGC` obtiene la mejor nota con **6,1** en 21 partidas (`KDA 3,11`, `DPM 807,59`, `Logra la meta`).
* **KPI 1 (toda la cohorte, cumple meta):** `Tomoko Kuroki#Kuro` con **Soraka (`SUPPORT`)** lidera con 44 partidas, `75,0%` de winrate, `KDA 3,36` y puntaje compuesto `75,0`.
* **KPI 4 (alertas de sobrecarga):** `Gordo Y Cabezon#Tomm` registra el máximo diario con `13` partidas (`5,76` horas, winrate `46,15%`) el `2026-04-04`.

#### Comandos de reproducción y verificación

```powershell
# 1. Desde ETL_lol/: verificar capa BI y rol bi_reader
.\scripts\Init-BiLayer.ps1

# 2. Desde ETL_lol/agente_bi/: validar solo lectura, 8 herramientas y Gemini API
.\.venv\Scripts\python.exe verify_agent.py
.\.venv\Scripts\python.exe verify_agent.py --test-llm

# 3. Iniciar interfaz conversacional en http://localhost:8501
.\.venv\Scripts\streamlit.exe run app.py

# 4. Para ensayar demo desde vacío (conservando raw.* intacto) desde ETL_lol/:
.\scripts\Reset-DemoEmpty.ps1
# Luego en Airflow: disparar dag_00_pipeline_completo con {"solo_procesar_raw": true}
```

---

## Pendientes

- [ ] Alinear una **única captura de respaldo `.dump`** entre los tres integrantes antes de generar las cifras finales del informe (la captura local actual de Xexo tiene `7.630` hechos en `dw.fact_partidas`, mientras la validación de Joakin usó `9.100` hechos).
- [ ] Pausar los schedules automáticos de `dag_01` y `dag_02` en Airflow antes de la demo para evitar ejecuciones fallidas con `RIOT_API_KEY` expirada.
- [ ] Integrar las vistas DAR del KPI 3 en la aplicación Qlik Sense compartida del equipo y contrastar 1:1 las 3–4 consultas verificables del agente contra *Reporting*.
- [ ] Subir el commit limpio de `agente_bi/` y `README.md` verificando que ningún `.env` ni `.venv` quede rastreado.
- [ ] Aportar capturas organizadas del agente (estado vacío, estado poblado y trazabilidad SQL) y redactar la sección correspondiente del informe PDF y presentación (8–12 láminas).
- [ ] Realizar ensayos cronometrados de la demostración grupal (desde BI vacío) y práctica de preguntas individuales.
