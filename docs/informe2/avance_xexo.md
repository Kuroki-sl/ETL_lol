# Avance Xexo (Informe 2): normalización de roles, capa BI en PostgreSQL/Qlik Sense y ejecución desde RAW

> **Commits cubiertos:**
> - `4ddad7f` — `ajustes a adc y support` (2026-12-01)
> - `0e43db4` — `exponsicion puerto 5433, sql/05_bi_views.sql para coneccion con qlik sense en modo lectura, ejecicion desde capa raw` (2026-12-01)

## Reglas acordadas

### 1. Estandarización de roles `ADC` y `SUPPORT` (Commit `4ddad7f`)
- **Nomenclatura unificada de roles:** Los nombres técnicos devueltos por Match-V5 (`BOTTOM` y `UTILITY`) se consolidan como `ADC` y `SUPPORT` a lo largo de la documentación, consultas SQL, comentarios de esquema y capa de vistas BI, quedando la taxonomía oficial del proyecto en cinco roles: `TOP`, `JUNGLE`, `MIDDLE`, `ADC` y `SUPPORT`.
- **Consistencia en consultas analíticas:** Se actualizó [`sql/04_consulta_kpi_03_05_rol_meta.sql`](../../sql/04_consulta_kpi_03_05_rol_meta.sql) para evaluar los factores de referencia de KPI 3 y los filtros de KPI 5 sobre `ADC` y `SUPPORT`, además de alinear el encabezado de meta de KPI 3 al criterio estricto vigente (`Nota > 5.5`).
- **Alineación documental y de DDL:** Se actualizaron las referencias de filtros, tablas de factores y evidencias en [`README.md`](../../README.md), [`sql/01_init_db.sql`](../../sql/01_init_db.sql), [`docs/informe1/avance_hu03.md`](../informe1/avance_hu03.md) y [`docs/informe1/backlog_evaluacion.md`](../informe1/backlog_evaluacion.md).

---

### 2. Exposición del puerto `5433`, capa de vistas `bi.*` y acceso solo lectura para Qlik Sense (Commit `0e43db4`)
- **Exposición controlada de PostgreSQL:** El servicio `lol-postgres` en [`docker-compose.yaml`](../../docker-compose.yaml) publica el puerto `${PGHOST_PORT:-5433}:5432` para permitir conexiones locales desde Qlik Sense Desktop y el agente conversacional sin interferir con instalaciones locales en el `5432`. Además, monta [`sql/05_bi_views.sql`](../../sql/05_bi_views.sql) en `/docker-entrypoint-initdb.d/` para inicializar automáticamente la capa BI en despliegues nuevos.
- **Principio de mínimo privilegio (`bi_reader`):** Se creó el rol de solo lectura `bi_reader` con `CONNECT` sobre `gestion_lol`, `USAGE` sobre `bi`, `mart`, `dw` y `public`, y permisos `SELECT` exclusivos sobre las tablas/vistas de `bi`, `mart`, `dw` y `public.etl_audit` (incluyendo `ALTER DEFAULT PRIVILEGES`).
- **Gestión segura de credenciales:** Ninguna contraseña se versiona en Git. La plantilla [`.env.example`](../../.env.example) agrega `PGHOST_PORT=5433` y `BI_READER_PASSWORD`, mientras [`.gitignore`](../../.gitignore) protege los archivos `.env` y el entorno virtual de `agente_bi/`. La clave del rol `bi_reader` se asigna localmente mediante [`scripts/Init-BiLayer.ps1`](../../scripts/Init-BiLayer.ps1).
- **Diseño asociativo limpio para Qlik Sense (0 `$Syn` y 0 bucles):**
  - **Eje central:** `bi.v_dim_jugador` conectado por `puuid`.
  - **Hechos y tiempo:** `bi.v_fact_partidas` (filtrado a `queue_id = 420`) se enlaza a `bi.v_dim_jugador` por `puuid` y a `bi.v_dim_tiempo` por `id_tiempo`.
  - **KPIs individuales (KPI 1 a KPI 4):** Se enlazan únicamente por `puuid`; el resto de sus atributos se prefija (`kpi1_*`, `kpi2_*`, `kpi3_*`, `kpi4_*`) para impedir llaves sintéticas o referencias circulares.
  - **Islas analíticas:** `bi.v_kpi_05_meta_parche` (`kpi5_*`, evaluación global de los 10 participantes por partida) y `bi.v_etl_audit` (`audit_*`, frescura y auditoría de corridas) se mantienen desacopladas del grafo de jugador.
  - **Normalización defensiva en vistas:** Todas las vistas con columna de rol (`v_fact_partidas`, `v_kpi_01_campeones`, `v_kpi_03_calificacion_rol`, `v_kpi_05_meta_parche`) aplican `CASE` para asegurar la presentación homogénea de `ADC` y `SUPPORT`.

---

### 3. Reprocesamiento desde capa RAW (`solo_procesar_raw`) y ciclo de demo desde vacío (Commit `0e43db4`)
- **Ejecución desacoplada de la API de Riot:** El orquestador [`dags/dag_00_pipeline_completo.py`](../../dags/dag_00_pipeline_completo.py) habilita `render_template_as_native_obj=True` y propaga el parámetro `{"solo_procesar_raw": true}` (y `max_partidas_por_jugador`) a [`dags/dag_01_perfil_jugador.py`](../../dags/dag_01_perfil_jugador.py) y [`dags/dag_02_partidas_jugador.py`](../../dags/dag_02_partidas_jugador.py).
- **Validación estricta de precondición en RAW:** Cuando `solo_procesar_raw` está activo, ambos DAGs omiten el health check y el consumo de Riot API, pero validan mediante `contar_raw_perfiles()` y `contar_raw_partidas()` en [`dags/etl_lol_utils.py`](../../dags/etl_lol_utils.py) que `raw.raw_perfil_jugador` y `raw.raw_partidas` contengan registros; si están vacías, fallan explícitamente.
- **Compatibilidad con vistas dependientes y rendimiento en vivo:**
  - En `ensure_analytics_schema()`, se verifica `information_schema.columns` antes de ejecutar `ALTER COLUMN nombre_jugador TYPE VARCHAR(100)` en `mart.kpi_03_calificacion_rol`, evitando bloqueos de PostgreSQL por dependencia con `bi.v_kpi_03_calificacion_rol`.
  - En `transform_and_load_staging_partidas()`, el upsert hacia `staging.stg_partidas` se migró de inserción fila a fila a ejecución por lote (`registros_batch`) para acelerar la recarga durante la demostración en vivo.
- **Reinicio controlado para demo:** [`scripts/Reset-DemoEmpty.ps1`](../../scripts/Reset-DemoEmpty.ps1) vacía en una sola transacción `staging.*`, `dw.*`, `mart.*` y `public.etl_audit` (opcionalmente conservable con `-ConservarAuditoria`), manteniendo intacta la capa `raw.*` y solicitando confirmación explícita (`VACIAR`, o `-Force`).

---

### Catálogo de vistas BI implementadas en `sql/05_bi_views.sql` y cargadas en `bi/qlik_load_script.qvs`

| Vista PostgreSQL (`bi.*`) | Tabla en Qlik Sense | Fuente Principal | Llave de Asociación | Enriquecimiento Analítico Agregado |
| :--- | :--- | :--- | :---: | :--- |
| **`bi.v_dim_jugador`** | `DimJugador` | `dw.dim_jugador` | `puuid` | Bandera `es_cohorte_objetivo` y etiqueta `tipo_jugador` (`Cohorte Objetivo` vs `Otro Participante`) |
| **`bi.v_dim_tiempo`** | `DimTiempo` | `dw.dim_tiempo` | `id_tiempo` | Orden explícito `bloque_horario_orden` (1–6) y descripción legible `bloque_horario_desc` |
| **`bi.v_fact_partidas`** | `FactPartidas` | `dw.fact_partidas` | `puuid`, `id_tiempo` | Filtro `queue_id = 420`, normalización `ADC`/`SUPPORT`, métricas `duracion_horas`, `dpm`, `gpm`, `vspm`, `torres_min`, `victoria_num`, `resultado_label` |
| **`bi.v_kpi_01_campeones`** | `KPI01_Campeones` | `mart.kpi_01_mejores_campeones` | `puuid` | Normalización de rol, `kpi1_derrotas` y etiqueta `kpi1_cumple_meta_label` |
| **`bi.v_kpi_02_horario`** | `KPI02_Horario` | `mart.kpi_02_winrate_horario` + `dw.fact_partidas` | `puuid` | Cálculo de `kpi2_winrate_global_pct`, brecha `kpi2_dif_vs_global_pct`, orden y descripción de bloque |
| **`bi.v_kpi_03_calificacion_rol`** | `KPI03_CalificacionRol` | `mart.kpi_03_calificacion_rol` | `puuid` | Normalización de rol y texto explicativo `kpi3_factores_referencia` con metas por rol |
| **`bi.v_kpi_04_actividad_diaria`** | `KPI04_ActividadDiaria` | `mart.kpi_04_control_actividad_diaria` | `puuid` | Clasificación legible `kpi4_estado_actividad` (`Alerta Sobrecarga (>=7)` vs `Actividad Moderada (<7)`) |
| **`bi.v_kpi_05_meta_parche`** | `KPI05_MetaParche` | `mart.kpi_05_tierlist_meta_vs_otp` | *(Isla analítica)* | Normalización de rol para análisis global por campeón, rol y parche |
| **`bi.v_etl_audit`** | `ETLAudit` | `public.etl_audit` | *(Isla de auditoría)* | Trazabilidad de corridas, duración, porcentaje de nulos y frescura de carga en dashboard |

**Hallazgos técnicos y de gestión:**
* El modelo asociativo de 9 tablas cargado en [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) (organizado en las pestañas `Main`, `Modelo_DW`, `KPIs_Mart` y `Auditoria`, con configuración regional `es-CL`) elimina de raíz llaves sintéticas (`$Syn`) y ciclos sin sacrificar capacidad de filtrado cruzado por jugador, campeón o tiempo.
* El script [`scripts/Init-BiLayer.ps1`](../../scripts/Init-BiLayer.ps1) valida automáticamente la conectividad y visibilidad de las 9 vistas ejecutando la consulta de verificación en `information_schema.views` directamente autenticado como `bi_reader`.

---

## Trazabilidad de Extremo a Extremo (RAW → STAGING → DW → MART → BI)

1. **RAW (`raw.raw_perfil_jugador` y `raw.raw_partidas`):** Conserva los payloads JSON originales de Riot API. En modo demostración (`{"solo_procesar_raw": true}`), `dag_01_perfil_jugador` y `dag_02_partidas_jugador` omiten la extracción externa y validan que existan registros precargados antes de continuar.
2. **STAGING (`staging.stg_jugador` y `staging.stg_partidas`):** Reconstruye las tablas limpias dentro de transacciones atómicas, normalizando los roles a `TOP`, `JUNGLE`, `MIDDLE`, `ADC` y `SUPPORT` y ejecutando carga por lote (`registros_batch`) para las participaciones Solo/Duo.
3. **Data Warehouse (`dw.dim_jugador`, `dw.dim_tiempo`, `dw.fact_partidas`):** Carga dimensiones y hechos en hora local `America/Santiago` y preserva integridad referencial para los cinco KPIs.
4. **Capa Mart (`mart.kpi_01_*` a `mart.kpi_05_*`):** `dag_03_calculo_kpis` recalcula los cinco indicadores y verifica la longitud de `nombre_jugador` en `mart.kpi_03_calificacion_rol` sin romper las vistas dependientes del esquema `bi`.
5. **Capa BI (`bi.v_*` + rol `bi_reader` → Qlik Sense Desktop):** Expone las 9 vistas enriquecidas a través de `localhost:5433` en modo solo lectura, listas para recarga inmediata desde [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) siguiendo [`bi/README_BI.md`](../../bi/README_BI.md).

---

## Ejecución de Scripts y Flujo de Demostración

Los scripts de inicialización BI, reinicio controlado y guía de conexión se encuentran en [`scripts/Init-BiLayer.ps1`](../../scripts/Init-BiLayer.ps1), [`scripts/Reset-DemoEmpty.ps1`](../../scripts/Reset-DemoEmpty.ps1) y [`bi/README_BI.md`](../../bi/README_BI.md):

```powershell
# 1. Exponer puerto 5433 en lol-postgres conservando los datos existentes
docker compose up -d lol-postgres

# 2. Crear/actualizar las 9 vistas del esquema bi.* y configurar el rol solo lectura bi_reader
.\scripts\Init-BiLayer.ps1

# 3. Preparar demo desde vacío (vacía staging.*, dw.*, mart.* y etl_audit; conserva raw.* intacta)
.\scripts\Reset-DemoEmpty.ps1
```

Luego, para poblar nuevamente todo el Data Warehouse y las vistas BI durante la demostración en vivo sin consultar la API externa, disparar `dag_00_pipeline_completo` en Airflow (`http://localhost:8080`) con la siguiente configuración y presionar **Cargar datos** en Qlik Sense Desktop al finalizar `dag_03_calculo_kpis`:

```json
{"solo_procesar_raw": true}
```
