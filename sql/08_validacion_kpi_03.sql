-- Validación de KPI 3 (Calificación integral de desempeño por rol) frente a los hechos del DW (mart.* y bi.*).
-- Solo lectura. Cada bloque de diferencias debe devolver 0 diferencias (0 filas)
-- cuando mart.kpi_03_calificacion_rol y bi.v_kpi_03_calificacion_rol coinciden con dw.fact_partidas.
-- Ejecutar después de recalcular los KPI (dag_03_calculo_kpis), aplicar
-- sql/05_bi_views.sql (Init-BiLayer.ps1) y sin cargas concurrentes.

-- ============================================================================
-- 0. CONTEOS DE REFERENCIA (confirmar que las tablas no estén vacías)
-- ============================================================================
SELECT 'dw.fact_partidas (queue_id=420)' AS origen, COUNT(*)::INT AS filas
FROM dw.fact_partidas
WHERE queue_id = 420
UNION ALL
SELECT 'mart.kpi_03_calificacion_rol', COUNT(*)::INT FROM mart.kpi_03_calificacion_rol
UNION ALL
SELECT 'bi.v_kpi_03_calificacion_rol', COUNT(*)::INT FROM bi.v_kpi_03_calificacion_rol;


-- ============================================================================
-- 1A. RESUMEN DE DIFERENCIAS: mart.kpi_03_calificacion_rol vs dw.fact_partidas
-- ============================================================================
-- Debe devolver diferencias = 0.
WITH metricas_rol AS (
    SELECT
        f.puuid,
        j.nombre_completo AS nombre_jugador,
        f.rol,
        COUNT(*)::INT AS partidas_jugadas,
        AVG(f.dano_campeones::NUMERIC / NULLIF(f.duracion_min, 0)) AS dpm,
        AVG(f.dano_torres::NUMERIC / NULLIF(f.duracion_min, 0)) AS torres_min,
        AVG(f.oro::NUMERIC / NULLIF(f.duracion_min, 0)) AS gpm,
        AVG(f.objetivos_neutrales::NUMERIC) AS objetivos_jg,
        AVG(f.vision::NUMERIC / NULLIF(f.duracion_min, 0)) AS vision_min,
        (SUM(f.asesinatos + f.asistencias)::NUMERIC / GREATEST(SUM(f.muertes), 1)) AS kda_periodo
    FROM dw.fact_partidas f
    JOIN dw.dim_jugador j ON j.puuid = f.puuid
    WHERE f.queue_id = 420
    GROUP BY f.puuid, j.nombre_completo, f.rol
),
factores AS (
    SELECT
        *,
        CASE
            WHEN rol = 'TOP' THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 650.0)) END
            WHEN rol IN ('JUNGLE', 'MIDDLE') THEN CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 4.5)) END
            WHEN rol IN ('BOTTOM', 'ADC') THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 750.0)) END
            WHEN rol IN ('UTILITY', 'SUPPORT') THEN CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 4.0)) END
            ELSE CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 3.5)) END
        END AS factor_1,
        CASE
            WHEN rol = 'TOP' THEN CASE WHEN torres_min IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, torres_min / 200.0)) END
            WHEN rol = 'JUNGLE' THEN CASE WHEN objetivos_jg IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, objetivos_jg / 3.0)) END
            WHEN rol = 'MIDDLE' THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 700.0)) END
            WHEN rol IN ('BOTTOM', 'ADC') THEN CASE WHEN gpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, gpm / 500.0)) END
            WHEN rol IN ('UTILITY', 'SUPPORT') THEN CASE WHEN vision_min IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, vision_min / 2.0)) END
            ELSE CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 650.0)) END
        END AS factor_2
    FROM metricas_rol
),
esperado AS (
    SELECT
        puuid,
        nombre_jugador,
        rol,
        partidas_jugadas,
        ROUND(kda_periodo::NUMERIC, 2) AS kda_esp,
        ROUND(dpm::NUMERIC, 2) AS dpm_esp,
        ROUND(gpm::NUMERIC, 2) AS gpm_esp,
        ROUND(vision_min::NUMERIC, 2) AS vision_esp,
        ROUND(torres_min::NUMERIC, 2) AS torres_esp,
        ROUND(objetivos_jg::NUMERIC, 2) AS obj_jg_esp,
        CASE
            WHEN partidas_jugadas < 10 OR factor_1 IS NULL OR factor_2 IS NULL THEN NULL
            ELSE ROUND((1.0 + 6.0 * ((factor_1 + factor_2) / 2.0))::NUMERIC, 1)
        END AS nota_esp
    FROM factores
),
esperado_con_estado AS (
    SELECT
        *,
        CASE
            WHEN partidas_jugadas < 10 THEN 'Muestra insuficiente'
            WHEN nota_esp IS NULL THEN 'Métricas insuficientes'
            WHEN nota_esp > 5.5 THEN 'Logra la meta'
            ELSE 'No logró la meta'
        END AS estado_esp
    FROM esperado
)
SELECT
    'KPI 3 (mart.kpi_03_calificacion_rol vs dw.fact_partidas)' AS validacion,
    COUNT(*) FILTER (WHERE e.puuid IS NOT NULL)::INT AS filas_dw,
    COUNT(*) FILTER (WHERE k.puuid IS NOT NULL)::INT AS filas_mart,
    COUNT(*) FILTER (
        WHERE e.puuid IS NULL OR k.puuid IS NULL
           OR e.nombre_jugador IS DISTINCT FROM k.nombre_jugador
           OR e.partidas_jugadas IS DISTINCT FROM k.partidas_jugadas
           OR e.kda_esp IS DISTINCT FROM k.kda_promedio
           OR e.dpm_esp IS DISTINCT FROM k.dpm_promedio
           OR e.gpm_esp IS DISTINCT FROM k.gpm_promedio
           OR e.vision_esp IS DISTINCT FROM k.vision_min_promedio
           OR e.torres_esp IS DISTINCT FROM k.torres_min_promedio
           OR e.obj_jg_esp IS DISTINCT FROM k.objetivos_jg_promedio
           OR e.nota_esp IS DISTINCT FROM k.nota_escala_1_a_7
           OR e.estado_esp IS DISTINCT FROM k.estado_rendimiento
    )::INT AS diferencias
FROM esperado_con_estado e
FULL OUTER JOIN mart.kpi_03_calificacion_rol k
    ON e.puuid = k.puuid AND e.rol = k.rol;


-- ============================================================================
-- 1B. DETALLE DE DIFERENCIAS (debe devolver 0 filas)
-- ============================================================================
WITH metricas_rol AS (
    SELECT
        f.puuid,
        j.nombre_completo AS nombre_jugador,
        f.rol,
        COUNT(*)::INT AS partidas_jugadas,
        AVG(f.dano_campeones::NUMERIC / NULLIF(f.duracion_min, 0)) AS dpm,
        AVG(f.dano_torres::NUMERIC / NULLIF(f.duracion_min, 0)) AS torres_min,
        AVG(f.oro::NUMERIC / NULLIF(f.duracion_min, 0)) AS gpm,
        AVG(f.objetivos_neutrales::NUMERIC) AS objetivos_jg,
        AVG(f.vision::NUMERIC / NULLIF(f.duracion_min, 0)) AS vision_min,
        (SUM(f.asesinatos + f.asistencias)::NUMERIC / GREATEST(SUM(f.muertes), 1)) AS kda_periodo
    FROM dw.fact_partidas f
    JOIN dw.dim_jugador j ON j.puuid = f.puuid
    WHERE f.queue_id = 420
    GROUP BY f.puuid, j.nombre_completo, f.rol
),
factores AS (
    SELECT
        *,
        CASE
            WHEN rol = 'TOP' THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 650.0)) END
            WHEN rol IN ('JUNGLE', 'MIDDLE') THEN CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 4.5)) END
            WHEN rol IN ('BOTTOM', 'ADC') THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 750.0)) END
            WHEN rol IN ('UTILITY', 'SUPPORT') THEN CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 4.0)) END
            ELSE CASE WHEN kda_periodo IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, kda_periodo / 3.5)) END
        END AS factor_1,
        CASE
            WHEN rol = 'TOP' THEN CASE WHEN torres_min IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, torres_min / 200.0)) END
            WHEN rol = 'JUNGLE' THEN CASE WHEN objetivos_jg IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, objetivos_jg / 3.0)) END
            WHEN rol = 'MIDDLE' THEN CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 700.0)) END
            WHEN rol IN ('BOTTOM', 'ADC') THEN CASE WHEN gpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, gpm / 500.0)) END
            WHEN rol IN ('UTILITY', 'SUPPORT') THEN CASE WHEN vision_min IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, vision_min / 2.0)) END
            ELSE CASE WHEN dpm IS NULL THEN NULL ELSE LEAST(1.0, GREATEST(0.0, dpm / 650.0)) END
        END AS factor_2
    FROM metricas_rol
),
esperado AS (
    SELECT
        puuid,
        nombre_jugador,
        rol,
        partidas_jugadas,
        ROUND(kda_periodo::NUMERIC, 2) AS kda_esp,
        ROUND(dpm::NUMERIC, 2) AS dpm_esp,
        ROUND(gpm::NUMERIC, 2) AS gpm_esp,
        ROUND(vision_min::NUMERIC, 2) AS vision_esp,
        ROUND(torres_min::NUMERIC, 2) AS torres_esp,
        ROUND(objetivos_jg::NUMERIC, 2) AS obj_jg_esp,
        CASE
            WHEN partidas_jugadas < 10 OR factor_1 IS NULL OR factor_2 IS NULL THEN NULL
            ELSE ROUND((1.0 + 6.0 * ((factor_1 + factor_2) / 2.0))::NUMERIC, 1)
        END AS nota_esp
    FROM factores
),
esperado_con_estado AS (
    SELECT
        *,
        CASE
            WHEN partidas_jugadas < 10 THEN 'Muestra insuficiente'
            WHEN nota_esp IS NULL THEN 'Métricas insuficientes'
            WHEN nota_esp > 5.5 THEN 'Logra la meta'
            ELSE 'No logró la meta'
        END AS estado_esp
    FROM esperado
)
SELECT
    COALESCE(e.puuid, k.puuid) AS puuid,
    COALESCE(e.rol, k.rol) AS rol,
    e.partidas_jugadas AS partidas_dw, k.partidas_jugadas AS partidas_mart,
    e.kda_esp AS kda_dw, k.kda_promedio AS kda_mart,
    e.dpm_esp AS dpm_dw, k.dpm_promedio AS dpm_mart,
    e.gpm_esp AS gpm_dw, k.gpm_promedio AS gpm_mart,
    e.vision_esp AS vision_dw, k.vision_min_promedio AS vision_mart,
    e.torres_esp AS torres_dw, k.torres_min_promedio AS torres_mart,
    e.obj_jg_esp AS obj_jg_dw, k.objetivos_jg_promedio AS obj_jg_mart,
    e.nota_esp AS nota_dw, k.nota_escala_1_a_7 AS nota_mart,
    e.estado_esp AS estado_dw, k.estado_rendimiento AS estado_mart
FROM esperado_con_estado e
FULL OUTER JOIN mart.kpi_03_calificacion_rol k
    ON e.puuid = k.puuid AND e.rol = k.rol
WHERE e.puuid IS NULL OR k.puuid IS NULL
   OR e.nombre_jugador IS DISTINCT FROM k.nombre_jugador
   OR e.partidas_jugadas IS DISTINCT FROM k.partidas_jugadas
   OR e.kda_esp IS DISTINCT FROM k.kda_promedio
   OR e.dpm_esp IS DISTINCT FROM k.dpm_promedio
   OR e.gpm_esp IS DISTINCT FROM k.gpm_promedio
   OR e.vision_esp IS DISTINCT FROM k.vision_min_promedio
   OR e.torres_esp IS DISTINCT FROM k.torres_min_promedio
   OR e.obj_jg_esp IS DISTINCT FROM k.objetivos_jg_promedio
   OR e.nota_esp IS DISTINCT FROM k.nota_escala_1_a_7
   OR e.estado_esp IS DISTINCT FROM k.estado_rendimiento;


-- ============================================================================
-- 2. VALIDACIÓN CAPA BI: bi.v_kpi_03_calificacion_rol vs mart.kpi_03_calificacion_rol
-- ============================================================================
-- Verifica normalización defensiva de roles (BOTTOM->ADC, UTILITY->SUPPORT)
-- y coincidencia exacta de todas las columnas kpi3_*. Debe devolver diferencias = 0.
WITH mart_norm AS (
    SELECT
        k.puuid,
        k.nombre_jugador,
        CASE UPPER(k.rol)
            WHEN 'BOTTOM' THEN 'ADC'
            WHEN 'UTILITY' THEN 'SUPPORT'
            ELSE UPPER(k.rol)
        END AS rol_norm,
        k.partidas_jugadas,
        k.kda_promedio,
        k.dpm_promedio,
        k.gpm_promedio,
        k.vision_min_promedio,
        k.torres_min_promedio,
        k.objetivos_jg_promedio,
        k.nota_escala_1_a_7,
        k.estado_rendimiento
    FROM mart.kpi_03_calificacion_rol k
)
SELECT
    'KPI 3 (bi.v_kpi_03_calificacion_rol vs mart.kpi_03_calificacion_rol)' AS validacion,
    COUNT(*) FILTER (WHERE m.puuid IS NOT NULL)::INT AS filas_mart,
    COUNT(*) FILTER (WHERE v.puuid IS NOT NULL)::INT AS filas_bi,
    COUNT(*) FILTER (
        WHERE m.puuid IS NULL OR v.puuid IS NULL
           OR m.nombre_jugador IS DISTINCT FROM v.kpi3_nombre_jugador
           OR m.partidas_jugadas IS DISTINCT FROM v.kpi3_partidas
           OR m.kda_promedio IS DISTINCT FROM v.kpi3_kda
           OR m.dpm_promedio IS DISTINCT FROM v.kpi3_dpm
           OR m.gpm_promedio IS DISTINCT FROM v.kpi3_gpm
           OR m.vision_min_promedio IS DISTINCT FROM v.kpi3_vspm
           OR m.torres_min_promedio IS DISTINCT FROM v.kpi3_torres_min
           OR m.objetivos_jg_promedio IS DISTINCT FROM v.kpi3_obj_jg
           OR m.nota_escala_1_a_7 IS DISTINCT FROM v.kpi3_nota
           OR m.estado_rendimiento IS DISTINCT FROM v.kpi3_estado_rendimiento
    )::INT AS diferencias
FROM mart_norm m
FULL OUTER JOIN bi.v_kpi_03_calificacion_rol v
    ON m.puuid = v.puuid AND m.rol_norm = v.kpi3_rol;
