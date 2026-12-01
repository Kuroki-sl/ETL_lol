[CmdletBinding()]
param(
    [switch]$ConservarAuditoria,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $repoRoot
try {
    $containerId = (docker compose ps -q lol-postgres).Trim()
    if (-not $containerId) {
        throw "El servicio lol-postgres no está activo. Inícialo con: docker compose up -d lol-postgres"
    }

    if (-not $Force) {
        Write-Warning "Este script vaciará staging.*, dw.*, mart.* (y public.etl_audit) CONSERVANDO intacta la capa raw.* para la demo en vivo."
        $confirm = Read-Host "Escribe VACIAR para continuar"
        if ($confirm -cne "VACIAR") {
            throw "Operación cancelada. No se modificó la base de datos."
        }
    }

    $auditTruncate = if ($ConservarAuditoria) { "" } else { "TRUNCATE TABLE public.etl_audit RESTART IDENTITY;" }

    $sqlReset = @"
BEGIN;
TRUNCATE TABLE
    mart.kpi_01_mejores_campeones,
    mart.kpi_02_winrate_horario,
    mart.kpi_03_calificacion_rol,
    mart.kpi_04_control_actividad_diaria,
    mart.kpi_05_tierlist_meta_vs_otp,
    dw.fact_partidas,
    dw.dim_tiempo,
    dw.dim_jugador,
    staging.stg_partidas,
    staging.stg_jugador
RESTART IDENTITY CASCADE;
$auditTruncate
COMMIT;
"@

    $sqlReset | docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol > $null
    if ($LASTEXITCODE -ne 0) {
        throw "Falló el reinicio limpio de staging/dw/mart."
    }

    Write-Output ""
    Write-Output "Estado actual de tablas tras reinicio para demo (raw intacto, resto en 0):"
    $sqlVerify = @"
SELECT 'raw.raw_perfil_jugador' AS tabla, COUNT(*) AS filas FROM raw.raw_perfil_jugador
UNION ALL SELECT 'raw.raw_partidas', COUNT(*) FROM raw.raw_partidas
UNION ALL SELECT 'staging.stg_jugador', COUNT(*) FROM staging.stg_jugador
UNION ALL SELECT 'staging.stg_partidas', COUNT(*) FROM staging.stg_partidas
UNION ALL SELECT 'dw.dim_jugador', COUNT(*) FROM dw.dim_jugador
UNION ALL SELECT 'dw.dim_tiempo', COUNT(*) FROM dw.dim_tiempo
UNION ALL SELECT 'dw.fact_partidas', COUNT(*) FROM dw.fact_partidas
UNION ALL SELECT 'mart.kpi_01_mejores_campeones', COUNT(*) FROM mart.kpi_01_mejores_campeones
UNION ALL SELECT 'mart.kpi_02_winrate_horario', COUNT(*) FROM mart.kpi_02_winrate_horario
UNION ALL SELECT 'mart.kpi_03_calificacion_rol', COUNT(*) FROM mart.kpi_03_calificacion_rol
UNION ALL SELECT 'mart.kpi_04_control_actividad_diaria', COUNT(*) FROM mart.kpi_04_control_actividad_diaria
UNION ALL SELECT 'mart.kpi_05_tierlist_meta_vs_otp', COUNT(*) FROM mart.kpi_05_tierlist_meta_vs_otp
UNION ALL SELECT 'public.etl_audit', COUNT(*) FROM public.etl_audit;
"@
    $sqlVerify | docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol

    Write-Output ""
    Write-Output "Listo: recarga ahora Qlik Sense Desktop para mostrar todas las vistas vacías."
    Write-Output "Luego ejecuta en Airflow: dag_00_pipeline_completo con conf {`"solo_procesar_raw`": true}"
} finally {
    Pop-Location
}
