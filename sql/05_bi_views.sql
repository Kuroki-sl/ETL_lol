-- ============================================================================
-- Capa de Vistas BI (Esquema bi.*) y Rol Solo Lectura (bi_reader)
-- Proyecto: ETL_lol (INF-522 Evaluación 3 — Qlik Sense Desktop + Agente Gemini)
--
-- Diseño asociativo para Qlik Sense (0 llaves sintéticas $Syn, 0 bucles):
--   * Eje central: bi.v_dim_jugador (puuid)
--   * Hechos:      bi.v_fact_partidas (puuid, id_tiempo) -> bi.v_dim_tiempo (id_tiempo)
--   * KPIs 1 a 4:  enlazados a bi.v_dim_jugador ÚNICAMENTE por puuid; resto de
--                  atributos prefijados (kpi1_*, kpi2_*, kpi3_*, kpi4_*).
--   * KPI 5:       isla analítica global por campeón/rol/parche (kpi5_*).
--   * Auditoría:   isla de trazabilidad y frescura del ETL (audit_*).
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS bi;

-- 1. Dimensión Jugador (indica si pertenece a la cohorte objetivo monitoreada)
CREATE OR REPLACE VIEW bi.v_dim_jugador AS
SELECT
    j.puuid,
    j.nombre_completo,
    j.liga,
    j.nivel,
    j.lp_actuales,
    (LEFT(j.nombre_completo, 8) <> 'Jugador_') AS es_cohorte_objetivo,
    CASE
        WHEN LEFT(j.nombre_completo, 8) <> 'Jugador_' THEN 'Cohorte Objetivo'
        ELSE 'Otro Participante'
    END AS tipo_jugador,
    j.fecha_actualizacion AS jugador_fecha_actualizacion
FROM dw.dim_jugador j;

-- 2. Dimensión Tiempo (hora local America/Santiago con orden explícito de bloques)
CREATE OR REPLACE VIEW bi.v_dim_tiempo AS
SELECT
    t.id_tiempo,
    t.fecha,
    t.anio,
    t.mes,
    t.dia,
    BTRIM(t.dia_semana) AS dia_semana,
    t.hora,
    t.bloque_horario,
    CASE t.bloque_horario
        WHEN '00-03' THEN 1
        WHEN '04-07' THEN 2
        WHEN '08-11' THEN 3
        WHEN '12-15' THEN 4
        WHEN '16-19' THEN 5
        WHEN '20-23' THEN 6
        ELSE 99
    END AS bloque_horario_orden,
    CASE t.bloque_horario
        WHEN '00-03' THEN '00-03 Madrugada'
        WHEN '04-07' THEN '04-07 Temprano'
        WHEN '08-11' THEN '08-11 Mañana'
        WHEN '12-15' THEN '12-15 Mediodía/Tarde'
        WHEN '16-19' THEN '16-19 Tarde/Noche'
        WHEN '20-23' THEN '20-23 Noche'
        ELSE t.bloque_horario
    END AS bloque_horario_desc
FROM dw.dim_tiempo t;

-- 3. Tabla de Hechos Granular (Solo/Duo queue_id = 420) con métricas por minuto
CREATE OR REPLACE VIEW bi.v_fact_partidas AS
SELECT
    f.match_id,
    f.puuid,
    f.id_tiempo,
    f.queue_id,
    f.parche,
    f.campeon,
    CASE UPPER(f.rol)
        WHEN 'BOTTOM' THEN 'ADC'
        WHEN 'UTILITY' THEN 'SUPPORT'
        ELSE UPPER(f.rol)
    END AS rol,
    f.asesinatos,
    f.muertes,
    f.asistencias,
    f.kda,
    f.oro,
    f.dano_campeones,
    f.dano_torres,
    f.objetivos_neutrales,
    f.vision,
    f.duracion_min,
    ROUND((f.duracion_min / 60.0)::NUMERIC, 4) AS duracion_horas,
    ROUND((f.dano_campeones::NUMERIC / NULLIF(f.duracion_min, 0)), 2) AS dpm,
    ROUND((f.oro::NUMERIC / NULLIF(f.duracion_min, 0)), 2) AS gpm,
    ROUND((f.vision::NUMERIC / NULLIF(f.duracion_min, 0)), 2) AS vspm,
    ROUND((f.dano_torres::NUMERIC / NULLIF(f.duracion_min, 0)), 2) AS torres_min,
    f.victoria,
    CASE WHEN f.victoria THEN 1 ELSE 0 END AS victoria_num,
    CASE WHEN f.victoria THEN 'Victoria' ELSE 'Derrota' END AS resultado_label
FROM dw.fact_partidas f
WHERE f.queue_id = 420;

-- 4. KPI 1 — Rendimiento y Winrate por Campeón y Rol
CREATE OR REPLACE VIEW bi.v_kpi_01_campeones AS
SELECT
    k.puuid,
    k.nombre_jugador AS kpi1_nombre_jugador,
    k.campeon AS kpi1_campeon,
    CASE UPPER(k.rol)
        WHEN 'BOTTOM' THEN 'ADC'
        WHEN 'UTILITY' THEN 'SUPPORT'
        ELSE UPPER(k.rol)
    END AS kpi1_rol,
    k.partidas_jugadas AS kpi1_partidas,
    k.victorias AS kpi1_victorias,
    (k.partidas_jugadas - k.victorias) AS kpi1_derrotas,
    k.winrate_pct AS kpi1_winrate_pct,
    k.kda_promedio AS kpi1_kda,
    k.puntaje_compuesto AS kpi1_puntaje_compuesto,
    k.estado_muestra AS kpi1_estado_muestra,
    k.cumple_meta AS kpi1_cumple_meta,
    CASE
        WHEN k.cumple_meta IS TRUE THEN 'Cumple Meta (>55%)'
        WHEN k.cumple_meta IS FALSE THEN 'Bajo Meta (<=55%)'
        ELSE 'Sin Evaluar (<5 part.)'
    END AS kpi1_cumple_meta_label,
    k.fecha_calculo AS kpi1_fecha_calculo
FROM mart.kpi_01_mejores_campeones k;

-- 5. KPI 2 — Tasa de Victorias por Bloque Horario (enriquecida con winrate global)
CREATE OR REPLACE VIEW bi.v_kpi_02_horario AS
WITH winrate_global AS (
    SELECT
        f.puuid,
        COUNT(*)::INT AS total_partidas_global,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / NULLIF(COUNT(*), 0)) * 100, 2) AS winrate_global_pct
    FROM dw.fact_partidas f
    WHERE f.queue_id = 420
    GROUP BY f.puuid
)
SELECT
    k.puuid,
    k.nombre_jugador AS kpi2_nombre_jugador,
    k.bloque_horario AS kpi2_bloque_horario,
    CASE k.bloque_horario
        WHEN '00-03' THEN 1
        WHEN '04-07' THEN 2
        WHEN '08-11' THEN 3
        WHEN '12-15' THEN 4
        WHEN '16-19' THEN 5
        WHEN '20-23' THEN 6
        ELSE 99
    END AS kpi2_bloque_orden,
    CASE k.bloque_horario
        WHEN '00-03' THEN '00-03 Madrugada'
        WHEN '04-07' THEN '04-07 Temprano'
        WHEN '08-11' THEN '08-11 Mañana'
        WHEN '12-15' THEN '12-15 Mediodía/Tarde'
        WHEN '16-19' THEN '16-19 Tarde/Noche'
        WHEN '20-23' THEN '20-23 Noche'
        ELSE k.bloque_horario
    END AS kpi2_bloque_desc,
    k.partidas_jugadas AS kpi2_partidas,
    k.victorias AS kpi2_victorias,
    (k.partidas_jugadas - k.victorias) AS kpi2_derrotas,
    k.winrate_pct AS kpi2_winrate_pct,
    g.winrate_global_pct AS kpi2_winrate_global_pct,
    ROUND((k.winrate_pct - g.winrate_global_pct)::NUMERIC, 2) AS kpi2_dif_vs_global_pct,
    k.recomendacion_gestion AS kpi2_recomendacion,
    k.fecha_calculo AS kpi2_fecha_calculo
FROM mart.kpi_02_winrate_horario k
LEFT JOIN winrate_global g ON g.puuid = k.puuid;

-- 6. KPI 3 — Calificación Integral de Desempeño por Rol (Escala 1,0 a 7,0)
CREATE OR REPLACE VIEW bi.v_kpi_03_calificacion_rol AS
SELECT
    k.puuid,
    k.nombre_jugador AS kpi3_nombre_jugador,
    CASE UPPER(k.rol)
        WHEN 'BOTTOM' THEN 'ADC'
        WHEN 'UTILITY' THEN 'SUPPORT'
        ELSE UPPER(k.rol)
    END AS kpi3_rol,
    k.partidas_jugadas AS kpi3_partidas,
    k.kda_promedio AS kpi3_kda,
    k.dpm_promedio AS kpi3_dpm,
    k.gpm_promedio AS kpi3_gpm,
    k.vision_min_promedio AS kpi3_vspm,
    k.torres_min_promedio AS kpi3_torres_min,
    k.objetivos_jg_promedio AS kpi3_obj_jg,
    k.nota_escala_1_a_7 AS kpi3_nota,
    k.estado_rendimiento AS kpi3_estado_rendimiento,
    CASE
        WHEN UPPER(k.rol) = 'TOP' THEN 'DPM (ref 650) + Torres/min (ref 200)'
        WHEN UPPER(k.rol) = 'JUNGLE' THEN 'KDA (ref 4.5) + Obj JG/part (ref 3.0)'
        WHEN UPPER(k.rol) = 'MIDDLE' THEN 'KDA (ref 4.5) + DPM (ref 700)'
        WHEN UPPER(k.rol) IN ('ADC', 'BOTTOM') THEN 'DPM (ref 750) + GPM (ref 500)'
        WHEN UPPER(k.rol) IN ('SUPPORT', 'UTILITY') THEN 'KDA (ref 4.0) + Visión/min (ref 2.0)'
        ELSE 'KDA (ref 3.5) + DPM (ref 650)'
    END AS kpi3_factores_referencia,
    k.fecha_calculo AS kpi3_fecha_calculo
FROM mart.kpi_03_calificacion_rol k;

-- 7. KPI 4 — Control de Actividad Diaria y Sobrecarga
CREATE OR REPLACE VIEW bi.v_kpi_04_actividad_diaria AS
SELECT
    k.puuid,
    k.nombre_jugador AS kpi4_nombre_jugador,
    k.fecha AS kpi4_fecha,
    k.partidas_en_el_dia AS kpi4_partidas_dia,
    k.horas_jugadas_dia AS kpi4_horas_dia,
    k.winrate_del_dia AS kpi4_winrate_dia,
    k.alerta_sobrecarga AS kpi4_alerta_sobrecarga,
    CASE
        WHEN k.alerta_sobrecarga THEN 'Alerta Sobrecarga (>=7)'
        ELSE 'Actividad Moderada (<7)'
    END AS kpi4_estado_actividad,
    k.fecha_calculo AS kpi4_fecha_calculo
FROM mart.kpi_04_control_actividad_diaria k;

-- 8. KPI 5 — Meta Observado por Campeón, Rol y Parche (Isla Analítica Global)
CREATE OR REPLACE VIEW bi.v_kpi_05_meta_parche AS
SELECT
    k.campeon AS kpi5_campeon,
    CASE UPPER(k.rol)
        WHEN 'BOTTOM' THEN 'ADC'
        WHEN 'UTILITY' THEN 'SUPPORT'
        ELSE UPPER(k.rol)
    END AS kpi5_rol,
    k.parche AS kpi5_parche,
    k.partidas_totales AS kpi5_partidas_totales,
    k.winrate_global_pct AS kpi5_winrate_pct,
    k.kda_global AS kpi5_kda_global,
    k.clasificacion_tier AS kpi5_clasificacion_tier,
    k.fecha_calculo AS kpi5_fecha_calculo
FROM mart.kpi_05_tierlist_meta_vs_otp k;

-- 9. Auditoría y Frescura del ETL (Isla de Auditoría)
CREATE OR REPLACE VIEW bi.v_etl_audit AS
SELECT
    a.id_ejecucion AS audit_id,
    a.dag_name AS audit_dag,
    a.run_id AS audit_run_id,
    a.fecha_ejecucion AS audit_fecha,
    a.filas_leidas AS audit_filas_leidas,
    a.filas_cargadas AS audit_filas_cargadas,
    a.porcentaje_nulos AS audit_pct_nulos,
    a.duracion_seg AS audit_duracion_seg,
    a.estado AS audit_estado,
    a.mensaje_error AS audit_error
FROM public.etl_audit a;

-- ============================================================================
-- Rol de Solo Lectura (bi_reader) para Qlik Sense Desktop y Agente Gemini
-- La contraseña se asigna externamente con scripts/Init-BiLayer.ps1 (sin secretos en Git).
-- ============================================================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bi_reader') THEN
        CREATE ROLE bi_reader LOGIN;
    END IF;
END $$;

GRANT CONNECT ON DATABASE gestion_lol TO bi_reader;
GRANT USAGE ON SCHEMA bi, mart, dw, public TO bi_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA bi, mart, dw TO bi_reader;
GRANT SELECT ON TABLE public.etl_audit TO bi_reader;

ALTER DEFAULT PRIVILEGES IN SCHEMA bi GRANT SELECT ON TABLES TO bi_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA mart GRANT SELECT ON TABLES TO bi_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO bi_reader;
