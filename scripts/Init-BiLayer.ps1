[CmdletBinding()]
param(
    [string]$BiReaderPassword
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

# Lee BI_READER_PASSWORD desde .env si no se pasó como parámetro
if (-not $BiReaderPassword) {
    $envFile = Join-Path $repoRoot ".env"
    if (Test-Path -LiteralPath $envFile) {
        $match = Select-String -Path $envFile -Pattern '^\s*BI_READER_PASSWORD=(.+)$' | Select-Object -First 1
        if ($match) {
            $BiReaderPassword = $match.Matches[0].Groups[1].Value.Trim().Trim('"').Trim("'")
        }
    }
}

if (-not $BiReaderPassword) {
    $securePwd = Read-Host "Ingresa la contraseña local para el rol solo lectura 'bi_reader'" -AsSecureString
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePwd)
    try {
        $BiReaderPassword = [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

if ([string]::IsNullOrWhiteSpace($BiReaderPassword)) {
    throw "La contraseña para bi_reader no puede estar vacía."
}

Push-Location $repoRoot
try {
    $containerId = (docker compose ps -q lol-postgres).Trim()
    if (-not $containerId) {
        throw "El servicio lol-postgres no está activo. Inícialo con: docker compose up -d lol-postgres"
    }

    Write-Output "Aplicando capa de vistas BI (sql/05_bi_views.sql)..."
    $prevOutputEncoding = $OutputEncoding
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    try {
        Get-Content -LiteralPath (Join-Path $repoRoot "sql\05_bi_views.sql") -Encoding UTF8 -Raw |
            docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol
    } finally {
        $OutputEncoding = $prevOutputEncoding
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Error al aplicar sql/05_bi_views.sql."
    }

    $escapedPwd = $BiReaderPassword.Replace("'", "''")
    $sqlPwd = "ALTER ROLE bi_reader WITH LOGIN PASSWORD '$escapedPwd';"
    $sqlPwd | docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol > $null
    if ($LASTEXITCODE -ne 0) {
        throw "Error al configurar la contraseña del rol bi_reader."
    }

    Write-Output "Verificando vistas creadas en esquema bi..."
    $sqlCheck = @"
SELECT table_schema || '.' || table_name AS vista_bi
FROM information_schema.views
WHERE table_schema = 'bi'
ORDER BY table_name;
"@
    $sqlCheck | docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U bi_reader -d gestion_lol
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo validar lectura con el rol bi_reader."
    }

    Write-Output "Capa BI (esquema bi.* y rol solo lectura bi_reader) lista."
} finally {
    Pop-Location
}
