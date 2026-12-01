# Capa Business Intelligence — Qlik Sense Desktop (`ETL_lol/bi/`)

## 1. Preparar PostgreSQL (una sola vez)

Desde la carpeta `ETL_lol/` en PowerShell:

```powershell
# 1. Aplicar puerto 5433:5432 en lol-postgres (conserva tus datos existentes)
docker compose up -d lol-postgres

# 2. Crear esquema bi.* y usuario solo lectura bi_reader
.\scripts\Init-BiLayer.ps1
```

> Si agregas `BI_READER_PASSWORD=tu_clave_local` en `ETL_lol/.env`, `Init-BiLayer.ps1` la leerá automáticamente sin pedirla por consola.

---

## 2. Conectar Qlik Sense Desktop a PostgreSQL

1. Abre **Qlik Sense Desktop** y crea una aplicación nueva (sugerido: `lol_analytics_dar`).
2. Abre **Editor de carga de datos** (*Data Load Editor*).
3. En el panel derecho (**Conexiones de datos**), haz clic en **Crear nueva conexión → PostgreSQL**:
   - **Nombre:** `PostgreSQL_GestionLol`
   - **Host:** `localhost`
   - **Puerto:** `5433`
   - **Base de datos:** `gestion_lol`
   - **Usuario:** `bi_reader`
   - **Contraseña:** la contraseña configurada con `Init-BiLayer.ps1`
4. Haz clic en **Probar conexión** y guarda.
5. Copia el contenido completo de [`qlik_load_script.qvs`](qlik_load_script.qvs) en el Editor de carga y presiona **Cargar datos**.
6. Abre el **Visor del modelo de datos** (*Data Model Viewer*) y confirma:
   - **0 llaves sintéticas (`$Syn`)**
   - **0 referencias circulares**
   - `DimJugador` enlazado por `puuid` a `FactPartidas`, `KPI01_Campeones`, `KPI02_Horario`, `KPI03_CalificacionRol` y `KPI04_ActividadDiaria`; `FactPartidas` enlazado a `DimTiempo` por `id_tiempo`; `KPI05_MetaParche` y `ETLAudit` como islas analíticas.

---

## 3. Ciclo de Demostración Obligatoria (Desde Vacío con `raw` precargado)

1. **Antes de iniciar la exposición:**
   ```powershell
   .\scripts\Reset-DemoEmpty.ps1
   ```
   Verifica en la salida que `raw.raw_perfil_jugador` y `raw.raw_partidas` mantienen sus registros, mientras `staging.*`, `dw.*` y `mart.*` quedan en `0`.
2. Presiona **Cargar datos** en Qlik Sense Desktop → todas las hojas (*Dashboard*, *Analysis*, *Reporting*) quedan limpiamente vacías.
3. **Durante la presentación en vivo:**
   - En Airflow UI (`http://localhost:8080`), dispara `dag_00_pipeline_completo` con **Trigger DAG w/ config**:
     ```json
     {"solo_procesar_raw": true}
     ```
   - Al terminar `dag_03_calculo_kpis` en `SUCCESS`, presiona **Cargar datos** en Qlik Sense Desktop → las 3 hojas DAR se pueblan al instante.
