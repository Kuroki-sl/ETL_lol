-- Validación de KPI 1 y KPI 5 frente a los hechos del DW (mart.* y bi.*).
-- Solo lectura. Cada bloque de diferencias debe devolver 0 diferencias (0 filas)
-- cuando mart.* y bi.* coinciden con dw.fact_partidas.
-- Ejecutar después de recalcular los KPI (dag_03_calculo_kpis), aplicar
-- sql/05_bi_views.sql (Init-BiLayer.ps1) y sin cargas concurrentes.

-- ============================================================================
-- 0. CONTEOS DE REFERENCIA Y CONTROL DE ROLES EN DW
-- ============================================================================
-- Un resultado vacío con tablas vacías no demuestra consistencia: comprobar
-- siempre que existan hechos en DW y filas en ambos KPI (mart y bi).

SELECT 'dw.fact_partidas (queue_id=420)' AS origen, COUNT(*)::INT AS filas
FROM dw.fact_partidas
WHERE queue_id = 420
UNION ALL
SELECT 'mart.kpi_01_mejores_campeones', COUNT(*)::INT FROM mart.kpi_01_mejores_campeones
UNION ALL
SELECT 'bi.v_kpi_01_campeones', COUNT(*)::INT FROM bi.v_kpi_01_campeones
UNION ALL
SELECT 'mart.kpi_05_tierlist_meta_vs_otp', COUNT(*)::INT FROM mart.kpi_05_tierlist_meta_vs_otp
UNION ALL
SELECT 'bi.v_kpi_05_meta_parche', COUNT(*)::INT FROM bi.v_kpi_05_meta_parche;

-- Control de normalización de roles en dw.fact_partidas (esperado: TOP, JUNGLE,
-- MIDDLE, ADC, SUPPORT; si aparecen BOTTOM o UTILITY, reprocesar desde raw).
SELECT
    rol,
    COUNT(*)::INT AS participaciones
FROM dw.fact_partidas
WHERE queue_id = 420
GROUP BY rol
ORDER BY participaciones DESC, rol;


-- ============================================================================
-- 1A. VALIDACIÓN KPI 1: mart.kpi_01_mejores_campeones vs dw.fact_partidas
-- ============================================================================
-- Contrasta partidas, victorias, derrotas, winrate, KDA agregado, puntaje
-- compuesto (desde >= 3), estado_muestra y cumple_meta (desde >= 5, > 55%).

-- Resumen de diferencias KPI 1 (mart vs DW): debe devolver diferencias = 0.
WITH agregados AS (
    SELECT
        f.puuid,
        f.campeon,
        f.rol,
        COUNT(*)::INT AS partidas,
        SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::INT AS victorias,
        (COUNT(*) - SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END))::INT AS derrotas,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_periodo
    FROM dw.fact_partidas f
    JOIN dw.dim_jugador j ON j.puuid = f.puuid
    WHERE f.queue_id = 420
    GROUP BY f.puuid, f.campeon, f.rol
),
esperado AS (
    SELECT
        puuid,
        campeon,
        rol,
        partidas,
        victorias,
        derrotas,
        winrate_pct,
        kda_periodo,
        CASE
            WHEN partidas >= 3 THEN
                ROUND((0.60 * winrate_pct
                     + 0.25 * LEAST(100.0, kda_periodo * 20.0)
                     + 0.15 * LEAST(100.0, partidas * 2.0))::NUMERIC, 2)
            ELSE NULL
        END AS puntaje_compuesto,
        CASE
            WHEN partidas < 3 THEN 'MUESTRA INSUFICIENTE'
            WHEN partidas < 5 THEN 'MUESTRA CORTA'
            ELSE 'MINIMO DE MUESTRA ALCANZADO'
        END AS estado_muestra,
        CASE
            WHEN partidas < 5 THEN NULL
            ELSE winrate_pct > 55.0
        END AS cumple_meta
    FROM agregados
)
SELECT
    'KPI 1 (mart.kpi_01_mejores_campeones vs dw.fact_partidas)' AS validacion,
    COUNT(*) FILTER (WHERE e.puuid IS NOT NULL)::INT AS filas_dw,
    COUNT(*) FILTER (WHERE k.puuid IS NOT NULL)::INT AS filas_mart,
    COUNT(*) FILTER (
        WHERE e.puuid IS NULL OR k.puuid IS NULL
           OR e.partidas IS DISTINCT FROM k.partidas_jugadas
           OR e.victorias IS DISTINCT FROM k.victorias
           OR e.derrotas IS DISTINCT FROM (k.partidas_jugadas - k.victorias)
           OR e.winrate_pct IS DISTINCT FROM k.winrate_pct
           OR e.kda_periodo IS DISTINCT FROM k.kda_promedio
           OR e.puntaje_compuesto IS DISTINCT FROM k.puntaje_compuesto
           OR e.estado_muestra IS DISTINCT FROM k.estado_muestra
           OR e.cumple_meta IS DISTINCT FROM k.cumple_meta
    )::INT AS diferencias
FROM esperado e
FULL OUTER JOIN mart.kpi_01_mejores_campeones k
    ON e.puuid = k.puuid
   AND e.campeon = k.campeon
   AND e.rol = k.rol;

-- Detalle de discrepancias KPI 1 (mart vs DW): debe devolver 0 filas.
WITH agregados AS (
    SELECT
        f.puuid,
        f.campeon,
        f.rol,
        COUNT(*)::INT AS partidas,
        SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::INT AS victorias,
        (COUNT(*) - SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END))::INT AS derrotas,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_periodo
    FROM dw.fact_partidas f
    JOIN dw.dim_jugador j ON j.puuid = f.puuid
    WHERE f.queue_id = 420
    GROUP BY f.puuid, f.campeon, f.rol
),
esperado AS (
    SELECT
        puuid,
        campeon,
        rol,
        partidas,
        victorias,
        derrotas,
        winrate_pct,
        kda_periodo,
        CASE
            WHEN partidas >= 3 THEN
                ROUND((0.60 * winrate_pct
                     + 0.25 * LEAST(100.0, kda_periodo * 20.0)
                     + 0.15 * LEAST(100.0, partidas * 2.0))::NUMERIC, 2)
            ELSE NULL
        END AS puntaje_compuesto,
        CASE
            WHEN partidas < 3 THEN 'MUESTRA INSUFICIENTE'
            WHEN partidas < 5 THEN 'MUESTRA CORTA'
            ELSE 'MINIMO DE MUESTRA ALCANZADO'
        END AS estado_muestra,
        CASE
            WHEN partidas < 5 THEN NULL
            ELSE winrate_pct > 55.0
        END AS cumple_meta
    FROM agregados
)
SELECT
    COALESCE(e.puuid, k.puuid) AS puuid,
    COALESCE(e.campeon, k.campeon) AS campeon,
    COALESCE(e.rol, k.rol) AS rol,
    e.partidas AS partidas_dw, k.partidas_jugadas AS partidas_mart,
    e.victorias AS victorias_dw, k.victorias AS victorias_mart,
    e.derrotas AS derrotas_dw, (k.partidas_jugadas - k.victorias) AS derrotas_mart,
    e.winrate_pct AS winrate_dw, k.winrate_pct AS winrate_mart,
    e.kda_periodo AS kda_dw, k.kda_promedio AS kda_mart,
    e.puntaje_compuesto AS puntaje_dw, k.puntaje_compuesto AS puntaje_mart,
    e.estado_muestra AS estado_dw, k.estado_muestra AS estado_mart,
    e.cumple_meta AS meta_dw, k.cumple_meta AS meta_mart
FROM esperado e
FULL OUTER JOIN mart.kpi_01_mejores_campeones k
    ON e.puuid = k.puuid
   AND e.campeon = k.campeon
   AND e.rol = k.rol
WHERE e.puuid IS NULL OR k.puuid IS NULL
   OR e.partidas IS DISTINCT FROM k.partidas_jugadas
   OR e.victorias IS DISTINCT FROM k.victorias
   OR e.derrotas IS DISTINCT FROM (k.partidas_jugadas - k.victorias)
   OR e.winrate_pct IS DISTINCT FROM k.winrate_pct
   OR e.kda_periodo IS DISTINCT FROM k.kda_promedio
   OR e.puntaje_compuesto IS DISTINCT FROM k.puntaje_compuesto
   OR e.estado_muestra IS DISTINCT FROM k.estado_muestra
   OR e.cumple_meta IS DISTINCT FROM k.cumple_meta;


-- ============================================================================
-- 1B. VALIDACIÓN KPI 1 EN VISTA BI: bi.v_kpi_01_campeones vs dw.fact_partidas
-- ============================================================================
-- Contrasta la vista que consume Qlik Sense (con roles normalizados ADC/SUPPORT,
-- derrotas y etiqueta kpi1_cumple_meta_label) frente a dw.fact_partidas.

WITH agregados AS (
    SELECT
        f.puuid,
        f.campeon,
        CASE UPPER(f.rol)
            WHEN 'BOTTOM' THEN 'ADC'
            WHEN 'UTILITY' THEN 'SUPPORT'
            ELSE UPPER(f.rol)
        END AS rol_norm,
        COUNT(*)::INT AS partidas,
        SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::INT AS victorias,
        (COUNT(*) - SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END))::INT AS derrotas,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_periodo
    FROM dw.fact_partidas f
    JOIN dw.dim_jugador j ON j.puuid = f.puuid
    WHERE f.queue_id = 420
    GROUP BY
        f.puuid,
        f.campeon,
        CASE UPPER(f.rol)
            WHEN 'BOTTOM' THEN 'ADC'
            WHEN 'UTILITY' THEN 'SUPPORT'
            ELSE UPPER(f.rol)
        END
),
esperado AS (
    SELECT
        puuid,
        campeon,
        rol_norm,
        partidas,
        victorias,
        derrotas,
        winrate_pct,
        kda_periodo,
        CASE
            WHEN partidas >= 3 THEN
                ROUND((0.60 * winrate_pct
                     + 0.25 * LEAST(100.0, kda_periodo * 20.0)
                     + 0.15 * LEAST(100.0, partidas * 2.0))::NUMERIC, 2)
            ELSE NULL
        END AS puntaje_compuesto,
        CASE
            WHEN partidas < 3 THEN 'MUESTRA INSUFICIENTE'
            WHEN partidas < 5 THEN 'MUESTRA CORTA'
            ELSE 'MINIMO DE MUESTRA ALCANZADO'
        END AS estado_muestra,
        CASE
            WHEN partidas < 5 THEN NULL
            ELSE winrate_pct > 55.0
        END AS cumple_meta,
        CASE
            WHEN partidas < 5 THEN 'Sin Evaluar (<5 part.)'
            WHEN winrate_pct > 55.0 THEN 'Cumple Meta (>55%)'
            ELSE 'Bajo Meta (<=55%)'
        END AS cumple_meta_label
    FROM agregados
)
SELECT
    'KPI 1 (bi.v_kpi_01_campeones vs dw.fact_partidas normalizado)' AS validacion,
    COUNT(*) FILTER (WHERE e.puuid IS NOT NULL)::INT AS filas_dw_norm,
    COUNT(*) FILTER (WHERE v.puuid IS NOT NULL)::INT AS filas_bi,
    COUNT(*) FILTER (
        WHERE e.puuid IS NULL OR v.puuid IS NULL
           OR e.partidas IS DISTINCT FROM v.kpi1_partidas
           OR e.victorias IS DISTINCT FROM v.kpi1_victorias
           OR e.derrotas IS DISTINCT FROM v.kpi1_derrotas
           OR e.winrate_pct IS DISTINCT FROM v.kpi1_winrate_pct
           OR e.kda_periodo IS DISTINCT FROM v.kpi1_kda
           OR e.puntaje_compuesto IS DISTINCT FROM v.kpi1_puntaje_compuesto
           OR e.estado_muestra IS DISTINCT FROM v.kpi1_estado_muestra
           OR e.cumple_meta IS DISTINCT FROM v.kpi1_cumple_meta
           OR e.cumple_meta_label IS DISTINCT FROM v.kpi1_cumple_meta_label
    )::INT AS diferencias
FROM esperado e
FULL OUTER JOIN bi.v_kpi_01_campeones v
    ON e.puuid = v.puuid
   AND e.campeon = v.kpi1_campeon
   AND e.rol_norm = v.kpi1_rol;


-- ============================================================================
-- 1C. EJEMPLO VERIFICABLE KPI 1 PARA JUGADOR DE LA COHORTE (Frikz#xoro)
-- ============================================================================
-- Cambia 'Frikz#xoro' por otro Riot ID de la cohorte para contrastar con Qlik.

WITH parametros AS (
    SELECT 'Frikz#xoro'::TEXT AS riot_id
)
SELECT
    v.kpi1_nombre_jugador AS jugador,
    v.kpi1_campeon AS campeon,
    v.kpi1_rol AS rol,
    v.kpi1_partidas AS partidas,
    v.kpi1_victorias AS victorias,
    v.kpi1_derrotas AS derrotas,
    v.kpi1_winrate_pct AS winrate_pct,
    v.kpi1_kda AS kda,
    v.kpi1_puntaje_compuesto AS puntaje_compuesto,
    v.kpi1_estado_muestra AS estado_muestra,
    v.kpi1_cumple_meta_label AS estado_meta
FROM bi.v_kpi_01_campeones v
CROSS JOIN parametros p
WHERE LOWER(v.kpi1_nombre_jugador) = LOWER(p.riot_id)
  AND v.kpi1_partidas >= 3
ORDER BY
    v.kpi1_puntaje_compuesto DESC NULLS LAST,
    v.kpi1_winrate_pct DESC,
    v.kpi1_partidas DESC,
    v.kpi1_campeon;

-- Resumen de distribución por estado de muestra y meta para el jugador ejemplo
WITH parametros AS (
    SELECT 'Frikz#xoro'::TEXT AS riot_id
)
SELECT
    v.kpi1_nombre_jugador AS jugador,
    v.kpi1_estado_muestra AS estado_muestra,
    v.kpi1_cumple_meta_label AS estado_meta,
    COUNT(*)::INT AS combinaciones_campeon_rol,
    SUM(v.kpi1_partidas)::INT AS partidas_acumuladas
FROM bi.v_kpi_01_campeones v
CROSS JOIN parametros p
WHERE LOWER(v.kpi1_nombre_jugador) = LOWER(p.riot_id)
GROUP BY v.kpi1_nombre_jugador, v.kpi1_estado_muestra, v.kpi1_cumple_meta_label
ORDER BY v.kpi1_estado_muestra, v.kpi1_cumple_meta_label;


-- ============================================================================
-- 2A. VALIDACIÓN KPI 5: mart.kpi_05_tierlist_meta_vs_otp vs dw.fact_partidas
-- ============================================================================
-- Contrasta partidas_totales, winrate_global_pct, kda_global y clasificacion_tier
-- por (campeon, rol, parche) considerando los 10 participantes Solo/Duo.

-- Resumen de diferencias KPI 5 (mart vs DW): debe devolver diferencias = 0.
WITH agregados AS (
    SELECT
        f.campeon,
        f.rol,
        f.parche,
        COUNT(*)::INT AS partidas_totales,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_global_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_global
    FROM dw.fact_partidas f
    WHERE f.queue_id = 420
    GROUP BY f.campeon, f.rol, f.parche
),
esperado AS (
    SELECT
        campeon,
        rol,
        parche,
        partidas_totales,
        winrate_global_pct,
        kda_global,
        CASE
            WHEN partidas_totales < 10 THEN 'Muestra insuficiente'
            WHEN winrate_global_pct > 52.0 THEN 'Destacado en la muestra'
            ELSE 'No supera el umbral'
        END AS clasificacion_tier
    FROM agregados
)
SELECT
    'KPI 5 (mart.kpi_05_tierlist_meta_vs_otp vs dw.fact_partidas)' AS validacion,
    COUNT(*) FILTER (WHERE e.campeon IS NOT NULL)::INT AS filas_dw,
    COUNT(*) FILTER (WHERE k.campeon IS NOT NULL)::INT AS filas_mart,
    COUNT(*) FILTER (
        WHERE e.campeon IS NULL OR k.campeon IS NULL
           OR e.partidas_totales IS DISTINCT FROM k.partidas_totales
           OR e.winrate_global_pct IS DISTINCT FROM k.winrate_global_pct
           OR e.kda_global IS DISTINCT FROM k.kda_global
           OR e.clasificacion_tier IS DISTINCT FROM k.clasificacion_tier
    )::INT AS diferencias
FROM esperado e
FULL OUTER JOIN mart.kpi_05_tierlist_meta_vs_otp k
    ON e.campeon = k.campeon
   AND e.rol = k.rol
   AND e.parche = k.parche;

-- Detalle de discrepancias KPI 5 (mart vs DW): debe devolver 0 filas.
WITH agregados AS (
    SELECT
        f.campeon,
        f.rol,
        f.parche,
        COUNT(*)::INT AS partidas_totales,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_global_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_global
    FROM dw.fact_partidas f
    WHERE f.queue_id = 420
    GROUP BY f.campeon, f.rol, f.parche
),
esperado AS (
    SELECT
        campeon,
        rol,
        parche,
        partidas_totales,
        winrate_global_pct,
        kda_global,
        CASE
            WHEN partidas_totales < 10 THEN 'Muestra insuficiente'
            WHEN winrate_global_pct > 52.0 THEN 'Destacado en la muestra'
            ELSE 'No supera el umbral'
        END AS clasificacion_tier
    FROM agregados
)
SELECT
    COALESCE(e.campeon, k.campeon) AS campeon,
    COALESCE(e.rol, k.rol) AS rol,
    COALESCE(e.parche, k.parche) AS parche,
    e.partidas_totales AS partidas_dw, k.partidas_totales AS partidas_mart,
    e.winrate_global_pct AS winrate_dw, k.winrate_global_pct AS winrate_mart,
    e.kda_global AS kda_dw, k.kda_global AS kda_mart,
    e.clasificacion_tier AS tier_dw, k.clasificacion_tier AS tier_mart
FROM esperado e
FULL OUTER JOIN mart.kpi_05_tierlist_meta_vs_otp k
    ON e.campeon = k.campeon
   AND e.rol = k.rol
   AND e.parche = k.parche
WHERE e.campeon IS NULL OR k.campeon IS NULL
   OR e.partidas_totales IS DISTINCT FROM k.partidas_totales
   OR e.winrate_global_pct IS DISTINCT FROM k.winrate_global_pct
   OR e.kda_global IS DISTINCT FROM k.kda_global
   OR e.clasificacion_tier IS DISTINCT FROM k.clasificacion_tier;


-- ============================================================================
-- 2B. VALIDACIÓN KPI 5 EN VISTA BI: bi.v_kpi_05_meta_parche vs dw.fact_partidas
-- ============================================================================
-- Contrasta la vista consumida por Qlik Sense (isla analítica con roles
-- normalizados ADC/SUPPORT) frente a dw.fact_partidas.

WITH agregados AS (
    SELECT
        f.campeon,
        CASE UPPER(f.rol)
            WHEN 'BOTTOM' THEN 'ADC'
            WHEN 'UTILITY' THEN 'SUPPORT'
            ELSE UPPER(f.rol)
        END AS rol_norm,
        f.parche,
        COUNT(*)::INT AS partidas_totales,
        ROUND((SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::NUMERIC / COUNT(*)) * 100, 2) AS winrate_global_pct,
        ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_global
    FROM dw.fact_partidas f
    WHERE f.queue_id = 420
    GROUP BY
        f.campeon,
        CASE UPPER(f.rol)
            WHEN 'BOTTOM' THEN 'ADC'
            WHEN 'UTILITY' THEN 'SUPPORT'
            ELSE UPPER(f.rol)
        END,
        f.parche
),
esperado AS (
    SELECT
        campeon,
        rol_norm,
        parche,
        partidas_totales,
        winrate_global_pct,
        kda_global,
        CASE
            WHEN partidas_totales < 10 THEN 'Muestra insuficiente'
            WHEN winrate_global_pct > 52.0 THEN 'Destacado en la muestra'
            ELSE 'No supera el umbral'
        END AS clasificacion_tier
    FROM agregados
)
SELECT
    'KPI 5 (bi.v_kpi_05_meta_parche vs dw.fact_partidas normalizado)' AS validacion,
    COUNT(*) FILTER (WHERE e.campeon IS NOT NULL)::INT AS filas_dw_norm,
    COUNT(*) FILTER (WHERE v.kpi5_campeon IS NOT NULL)::INT AS filas_bi,
    COUNT(*) FILTER (
        WHERE e.campeon IS NULL OR v.kpi5_campeon IS NULL
           OR e.partidas_totales IS DISTINCT FROM v.kpi5_partidas_totales
           OR e.winrate_global_pct IS DISTINCT FROM v.kpi5_winrate_pct
           OR e.kda_global IS DISTINCT FROM v.kpi5_kda_global
           OR e.clasificacion_tier IS DISTINCT FROM v.kpi5_clasificacion_tier
    )::INT AS diferencias
FROM esperado e
FULL OUTER JOIN bi.v_kpi_05_meta_parche v
    ON e.campeon = v.kpi5_campeon
   AND e.rol_norm = v.kpi5_rol
   AND e.parche = v.kpi5_parche;


-- ============================================================================
-- 2C. EJEMPLO VERIFICABLE KPI 5 ORDENADO NUMÉRICAMENTE POR PARCHE
-- ============================================================================
-- Ordena numéricamente (mayor.menor) evitando el error lexicográfico donde
-- '16.7' aparecería antes que '16.19'.

-- Resumen de parches presentes en la muestra (orden numérico descendente)
SELECT
    kpi5_parche AS parche,
    COUNT(*)::INT AS combinaciones_totales,
    COUNT(*) FILTER (WHERE kpi5_clasificacion_tier = 'Destacado en la muestra')::INT AS destacados,
    COUNT(*) FILTER (WHERE kpi5_clasificacion_tier = 'No supera el umbral')::INT AS no_supera_umbral,
    COUNT(*) FILTER (WHERE kpi5_clasificacion_tier = 'Muestra insuficiente')::INT AS muestra_insuficiente,
    SUM(kpi5_partidas_totales)::INT AS participaciones_totales
FROM bi.v_kpi_05_meta_parche
GROUP BY kpi5_parche
ORDER BY
    CASE WHEN kpi5_parche ~ '^[0-9]+\.[0-9]+$' THEN SPLIT_PART(kpi5_parche, '.', 1)::INT ELSE -1 END DESC,
    CASE WHEN kpi5_parche ~ '^[0-9]+\.[0-9]+$' THEN SPLIT_PART(kpi5_parche, '.', 2)::INT ELSE -1 END DESC,
    kpi5_parche DESC;

-- Top 25 combinaciones evaluables (>= 10 participaciones), priorizando parches
-- más recientes numéricamente y luego mayor winrate observado
SELECT
    kpi5_parche AS parche,
    kpi5_campeon AS campeon,
    kpi5_rol AS rol,
    kpi5_partidas_totales AS participaciones,
    kpi5_winrate_pct AS winrate_pct,
    kpi5_kda_global AS kda_global,
    kpi5_clasificacion_tier AS clasificacion_tier
FROM bi.v_kpi_05_meta_parche
WHERE kpi5_partidas_totales >= 10
ORDER BY
    CASE WHEN kpi5_parche ~ '^[0-9]+\.[0-9]+$' THEN SPLIT_PART(kpi5_parche, '.', 1)::INT ELSE -1 END DESC,
    CASE WHEN kpi5_parche ~ '^[0-9]+\.[0-9]+$' THEN SPLIT_PART(kpi5_parche, '.', 2)::INT ELSE -1 END DESC,
    kpi5_winrate_pct DESC,
    kpi5_partidas_totales DESC,
    kpi5_campeon ASC
LIMIT 25;
