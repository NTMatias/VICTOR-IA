param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Package,
    [Parameter(Mandatory=$true)][string]$Sha256,
    [Parameter(Mandatory=$true)][string]$Version,
    [Parameter(Mandatory=$true)][string]$Plan,
    [int]$WaitPid = 0,
    [switch]$Restart
)

$ErrorActionPreference = 'Stop'
$updates = Join-Path $Root 'data/updates'
$statePath = Join-Path $updates ('update-' + $Version + '.json')
$backupRoot = Join-Path $updates ('backup-' + $Version + '-' + (Get-Date -Format 'yyyyMMddHHmmss'))
$staging = Join-Path $updates ('stage-' + [Guid]::NewGuid().ToString('N'))
$updated = New-Object 'System.Collections.Generic.List[string]'

function Write-UpdateState {
    param([string]$Status, [string]$ErrorText = '')
    New-Item -ItemType Directory -Force -Path $updates | Out-Null
    [pscustomobject]@{
        status = $Status
        version = $Version
        error = $ErrorText
        finished = (Get-Date).ToUniversalTime().ToString('o')
    } | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
}

function Test-ProtectedPath {
    param([string]$Relative)
    $normalized = $Relative.Replace('\', '/')
    if ($normalized.StartsWith('data/')) {
        return -not ($normalized.StartsWith('data/models/') -or $normalized.StartsWith('data/agent_cli/'))
    }
    return ($normalized -eq '.env' -or $normalized.StartsWith('workspace/'))
}

try {
    New-Item -ItemType Directory -Force -Path $updates | Out-Null
    if ($WaitPid -gt 0) {
        while (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue) {
            Start-Sleep -Milliseconds 250
        }
    }
    if (-not (Test-Path -LiteralPath $Package)) {
        throw 'El paquete verificado no está disponible.'
    }
    $hashStream = [IO.File]::OpenRead($Package)
    $hashProvider = [System.Security.Cryptography.SHA256]::Create()
    $actualHash = [BitConverter]::ToString($hashProvider.ComputeHash($hashStream)).Replace('-', '').ToLowerInvariant()
    $hashProvider.Dispose()
    $hashStream.Dispose()
    if ($actualHash -ne $Sha256.ToLowerInvariant()) {
        throw 'El paquete cambió después de la verificación.'
    }
    Expand-Archive -LiteralPath $Package -DestinationPath $staging -Force
    $sourceRoot = Join-Path $staging 'VICTOR.IA'
    if (-not (Test-Path -LiteralPath $sourceRoot)) {
        $sourceRoot = $staging
    }
    $versionFile = Join-Path $sourceRoot 'victor/version.py'
    if (-not (Test-Path -LiteralPath $versionFile)) {
        throw 'El paquete no incluye la versión de VICTOR.'
    }
    $versionSource = [IO.File]::ReadAllText($versionFile)
    if ($versionSource -notmatch "VERSION\s*=\s*'([^']+)'") {
        throw 'La versión del paquete no es legible.'
    }
    if ($Matches[1] -ne $Version) {
        throw 'La versión del paquete no coincide con la publicación.'
    }

    foreach ($file in (Get-ChildItem -LiteralPath $sourceRoot -Recurse -File | Sort-Object FullName)) {
        $relative = $file.FullName.Substring($sourceRoot.Length + 1)
        if (Test-ProtectedPath $relative) {
            continue
        }
        $destination = Join-Path $Root $relative
        $destinationParent = Split-Path -Parent $destination
        if (-not (Test-Path -LiteralPath $destinationParent)) {
            New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
        }
        if (Test-Path -LiteralPath $destination) {
            $backup = Join-Path $backupRoot $relative
            $backupParent = Split-Path -Parent $backup
            if (-not (Test-Path -LiteralPath $backupParent)) {
                New-Item -ItemType Directory -Force -Path $backupParent | Out-Null
            }
            Copy-Item -LiteralPath $destination -Destination $backup -Force
        }
        Copy-Item -LiteralPath $file.FullName -Destination $destination -Force
        $updated.Add($relative)
    }

    if ($updated.Count -eq 0) {
        throw 'El paquete no contiene archivos instalables.'
    }
    if ($staging.StartsWith($updates)) {
        Remove-Item -LiteralPath $staging -Recurse -Force
    }
    Write-UpdateState -Status 'success'
    if ($Restart) {
        $python = Join-Path $Root 'python/pythonw.exe'
        if (-not (Test-Path -LiteralPath $python)) {
            $python = Join-Path $Root '.venv/Scripts/pythonw.exe'
        }
        if (-not (Test-Path -LiteralPath $python)) {
            throw 'No se encontró el intérprete para reiniciar VICTOR.'
        }
        Start-Process -FilePath $python -ArgumentList @('-X', 'utf8', ('"' + (Join-Path $Root 'main.py') + '"')) -WorkingDirectory $Root -WindowStyle Hidden
    }
    exit 0
}
catch {
    if ($updated.Count -gt 0 -and (Test-Path -LiteralPath $backupRoot)) {
        foreach ($relative in $updated) {
            $backup = Join-Path $backupRoot $relative
            if (Test-Path -LiteralPath $backup) {
                Copy-Item -LiteralPath $backup -Destination (Join-Path $Root $relative) -Force
            }
        }
    }
    Write-UpdateState -Status 'failed' -ErrorText $_.Exception.Message
    exit 1
}
