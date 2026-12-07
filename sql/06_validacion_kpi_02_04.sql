-- Validación de KPI 2 y KPI 4 frente a los hechos del DW.
-- Solo lectura. Cada consulta debe devolver cero filas si los valores coinciden.
-- Ejecutar después de recalcular los KPI y sin cargas concurrentes.

WITH esperado AS (
    SELECT f.puuid, t.bloque_horario, COUNT(*)::int AS partidas,
           SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END)::int AS victorias,
           ROUND(100.0 * SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END) / COUNT(*), 2) AS winrate
    FROM dw.fact_partidas f
    JOIN dw.dim_tiempo t ON t.id_tiempo = f.id_tiempo
    WHERE f.queue_id = 420
    GROUP BY f.puuid, t.bloque_horario
)
SELECT COALESCE(e.puuid, k.puuid) AS puuid,
       COALESCE(e.bloque_horario, k.bloque_horario) AS bloque,
       e.partidas AS partidas_dw, k.partidas_jugadas AS partidas_mart,
       e.victorias AS victorias_dw, k.victorias AS victorias_mart,
       e.winrate AS winrate_dw, k.winrate_pct AS winrate_mart
FROM esperado e
FULL OUTER JOIN mart.kpi_02_winrate_horario k
    ON e.puuid = k.puuid AND e.bloque_horario = k.bloque_horario
WHERE e.puuid IS NULL OR k.puuid IS NULL
   OR e.partidas IS DISTINCT FROM k.partidas_jugadas
   OR e.victorias IS DISTINCT FROM k.victorias
   OR e.winrate IS DISTINCT FROM k.winrate_pct;

WITH esperado AS (
    SELECT f.puuid, t.fecha, COUNT(*)::int AS partidas,
           ROUND((SUM(f.duracion_min) / 60.0)::numeric, 2) AS horas,
           CASE WHEN COUNT(*) >= 5 THEN
               ROUND(100.0 * SUM(CASE WHEN f.victoria THEN 1 ELSE 0 END) / COUNT(*), 2)
           ELSE NULL END AS winrate,
           COUNT(*) >= 7 AS alerta
    FROM dw.fact_partidas f
    JOIN dw.dim_tiempo t ON t.id_tiempo = f.id_tiempo
    WHERE f.queue_id = 420
    GROUP BY f.puuid, t.fecha
)
SELECT COALESCE(e.puuid, k.puuid) AS puuid, COALESCE(e.fecha, k.fecha) AS fecha,
       e.partidas AS partidas_dw, k.partidas_en_el_dia AS partidas_mart,
       e.horas AS horas_dw, k.horas_jugadas_dia AS horas_mart,
       e.winrate AS winrate_dw, k.winrate_del_dia AS winrate_mart,
       e.alerta AS alerta_dw, k.alerta_sobrecarga AS alerta_mart
FROM esperado e
FULL OUTER JOIN mart.kpi_04_control_actividad_diaria k
    ON e.puuid = k.puuid AND e.fecha = k.fecha
WHERE e.puuid IS NULL OR k.puuid IS NULL
   OR e.partidas IS DISTINCT FROM k.partidas_en_el_dia
   OR e.horas IS DISTINCT FROM k.horas_jugadas_dia
   OR e.winrate IS DISTINCT FROM k.winrate_del_dia
   OR e.alerta IS DISTINCT FROM k.alerta_sobrecarga;
