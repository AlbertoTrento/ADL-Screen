# ADL-SITE-PUBLISH v1
# Compilazione e schermate del progetto, senza aprire GitCode.
param(
    [Parameter(Mandatory = $true)][string[]]$BuildCommand,
    [string]$Executable = ''
)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $buildArgs = @()
    if ($BuildCommand.Count -gt 1) { $buildArgs = $BuildCommand[1..($BuildCommand.Count - 1)] }
    & $BuildCommand[0] @buildArgs
    if ($LASTEXITCODE -ne 0) { throw 'Compilazione non riuscita: cattura e pubblicazione interrotte.' }
    $captureArgs = @('tools/site_capture.py', 'capture')
    if ($Executable) { $captureArgs += @('--executable', $Executable) }
    & python @captureArgs
    if ($LASTEXITCODE -ne 0) { throw 'Schermate non approvate: pubblicazione interrotta.' }
    & python tools/site_capture.py check
    if ($LASTEXITCODE -ne 0) { throw 'Schermate non coerenti con questa versione: pubblicazione interrotta.' }
    Write-Output 'Build e schermate pronte. Includere sorgenti, sito.json e images/ nello stesso commit prima di tag, push e release.'
} finally { Pop-Location }
