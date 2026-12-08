# Agente Conversacional Conectado al BI (`ETL_lol/agente_bi/`)

Interfaz conversacional local en **Streamlit + Google Gemini (`google-genai`)** conectada directamente a PostgreSQL (`gestion_lol`, esquema `bi.*`) mediante el rol de solo lectura **`bi_reader`** — exactamente la misma fuente de datos que consume **Qlik Sense Desktop**.

---

## Arquitectura y Seguridad (Rúbrica INF-522 E3)

* **Sin conocimiento genérico ni alucinaciones:** Gemini utiliza *Function Calling* obligatorio con `temperature=0.1` sobre 8 herramientas tipadas en `db_tools.py`. Si la base analítica está vacía (`0` hechos antes de ejecutar el ETL), el agente lo informa explícitamente.
* **Trazabilidad verificable 1:1 con Qlik Sense:** Bajo cada respuesta se despliega un panel **«Origen de datos y consulta SQL ejecutada»** con la vista `bi.*`, tabla origen `mart.*`/`dw.*`, consulta SQL parametrizada exacta, parámetros aplicados y tabla interactiva con las filas reales devueltas por PostgreSQL.
* **Mínimo privilegio y cero secretos en código:**
  * Conexión exclusiva con rol PostgreSQL **`bi_reader`** (solo `SELECT`) y sesiones forzadas en modo `default_transaction_read_only=on` con `statement_timeout=8000`.
  * El LLM **nunca** ejecuta SQL arbitrario (solo funciones Python parametrizadas).
  * Se omite `puuid` en las salidas y nunca se exponen `GEMINI_API_KEY` ni `PGPASSWORD` en Git, interfaz o mensajes de error.

### Herramientas SQL disponibles (`db_tools.py`)

| Herramienta | Vista BI | Origen DW / Mart |
|---|---|---|
| `listar_jugadores_cohorte` | `bi.v_dim_jugador` | `dw.dim_jugador` |
| `consultar_resumen_cohorte` | `bi.v_fact_partidas`, `bi.v_dim_jugador`, `bi.v_dim_tiempo` | `dw.fact_partidas`, `dw.dim_jugador`, `dw.dim_tiempo` |
| `consultar_kpi1_campeones` | `bi.v_kpi_01_campeones` | `mart.kpi_01_mejores_campeones` |
| `consultar_kpi2_horarios` | `bi.v_kpi_02_horario` | `mart.kpi_02_winrate_horario` + `dw.fact_partidas` |
| `consultar_kpi3_calificacion_rol` | `bi.v_kpi_03_calificacion_rol` | `mart.kpi_03_calificacion_rol` |
| `consultar_kpi4_actividad_diaria` | `bi.v_kpi_04_actividad_diaria` | `mart.kpi_04_control_actividad_diaria` |
| `consultar_kpi5_meta_parche` | `bi.v_kpi_05_meta_parche` | `mart.kpi_05_tierlist_meta_vs_otp` |
| `consultar_estado_etl` | `bi.v_etl_audit` + conteos `bi.*` | `public.etl_audit` + `dw.*` + `mart.*` |

---

## Instalación y Configuración Local

Requisitos previos: Docker activo con `lol-postgres` levantado y capa `bi.*` + rol `bi_reader` inicializados (`..\scripts\Init-BiLayer.ps1`).

Desde PowerShell en `ETL_lol/agente_bi/`:

```powershell
# 1. Crear entorno virtual e instalar dependencias
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Configurar variables locales (archivo ignorado por Git)
Copy-Item .env.example .env
# Edita .env con PGPORT (5433 por defecto, o el PGHOST_PORT de ETL_lol/.env),
# PGPASSWORD (clave de bi_reader) y GEMINI_API_KEY (Google AI Studio).
```

---

## Verificación y Ejecución

### 1. Validación automatizada de seguridad y consultas SQL

```powershell
# Verifica conexión bi_reader, bloqueo real de escritura y las 8 herramientas SQL:
python verify_agent.py

# Verifica además 3 preguntas en lenguaje natural contra Gemini API:
python verify_agent.py --test-llm
```

### 2. Iniciar la interfaz conversacional (Streamlit)

```powershell
streamlit run app.py
```
si ya tienes el entorno activado (.venv):
python -m streamlit run app.py

Abre [http://localhost:8501](http://localhost:8501).

---

## Batería de Consultas Verificables para la Demo (contraste 1:1 con Qlik *Reporting*)

1. **Control de estado vacío (antes del ETL):** tras ejecutar `..\scripts\Reset-DemoEmpty.ps1`, el sidebar muestra `0 hechos` y al consultar el agente declara explícitamente que no existen registros cargados.
2. **KPI 1 (Campeones y Rol):** *«¿Cuáles son los mejores campeones de Frikz#xoro en MIDDLE y cuáles cumplen la meta de winrate?»* → contrastar con **Reporting Tab 1**.
3. **KPI 2 (Bloques Horarios):** *«¿En qué bloque horario rinde mejor Frikz#xoro comparado con su winrate global y en cuál baja su rendimiento?»* → contrastar con **Reporting Tab 2**.
4. **KPI 4 (Actividad Diaria y Sobrecarga):** *«¿Qué jugadores de la cohorte registraron alertas de sobrecarga diaria y cuántas partidas y horas jugaron esos días?»* → contrastar con **Reporting Tab 2**.
5. **KPI 3 y KPI 5 (Desempeño por Rol y Meta Observado):** *«¿Qué calificación por rol obtuvo Frikz#xoro y qué campeones destacan en el meta observado en ADC y SUPPORT?»* → contrastar con **Reporting Tab 3**.
