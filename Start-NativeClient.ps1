param(
    [string]$Server = 'byond://127.0.0.1:1337',
    [string]$ByondBin = '',
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$compatibility = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'compatibility.json') -Raw | ConvertFrom-Json

if (-not $ByondBin) {
    $candidates = @()
    if ($env:PRIMERA_BYOND_BIN) { $candidates += $env:PRIMERA_BYOND_BIN }
    if ($env:BS220_BYOND_BIN) { $candidates += $env:BS220_BYOND_BIN }
    $candidates += @(
        (Join-Path $PSScriptRoot 'byond\bin'),
        (Join-Path (Split-Path $PSScriptRoot -Parent) 'research\byond-516.1694\byond\byond\bin'),
        (Join-Path $PSScriptRoot '..\research\byond-516.1694\byond\byond\bin'),
        'C:\Program Files (x86)\BYOND\bin'
    )
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath (Join-Path $candidate 'dreamseeker.exe'))) {
            $ByondBin = (Resolve-Path -LiteralPath $candidate).Path
            break
        }
    }
    if (-not $ByondBin) { throw 'BYOND 516.1694 not found. Pass -ByondBin or set PRIMERA_BYOND_BIN.' }
}

foreach ($entry in $compatibility.sha256.PSObject.Properties) {
    $path = Join-Path $ByondBin $entry.Name
    if (-not (Test-Path -LiteralPath $path)) { throw "Missing $($entry.Name) in $ByondBin" }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($actual -ne $entry.Value) {
        throw "Unsupported BYOND binary: $($entry.Name). Expected $($compatibility.byondVersion) x86; do not bypass this check."
    }
}
if ($CheckOnly) { Write-Host "BYOND $($compatibility.byondVersion) binary hashes verified in $ByondBin."; return }
if ($Server -notmatch '^byond://[a-zA-Z0-9.:-]+$') { throw 'Expected byond://host:port' }
foreach ($name in @('launch.exe', 'scene_probe.dll')) {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot "bin\$name"))) { throw "Missing bin\$name. Run build.cmd first." }
}
New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot 'bin') | Out-Null
$env:PRIMERA_NATIVE_LOG = Join-Path $PSScriptRoot 'bin\scene-probe.log'
$env:PRIMERA_NATIVE_SNAPSHOT = Join-Path $PSScriptRoot 'bin\scene.bin'
$env:PRIMERA_NATIVE_TEXTURE = Join-Path $PSScriptRoot 'bin\native-texture.bmp'
$env:PRIMERA_NATIVE_FRAME = Join-Path $PSScriptRoot 'bin\native-frame.bmp'
$env:PRIMERA_VOLUME_LOG = Join-Path $PSScriptRoot 'bin\volume.log'
$env:PRIMERA_MODEL_INI = Join-Path $PSScriptRoot 'structure-models.ini'
& (Join-Path $PSScriptRoot 'bin\launch.exe') (Join-Path $ByondBin 'dreamseeker.exe') (Join-Path $PSScriptRoot 'bin\scene_probe.dll') $Server
if ($LASTEXITCODE -ne 0) { throw "Native launcher failed: $LASTEXITCODE" }
Write-Host "Probe log: $env:PRIMERA_NATIVE_LOG"
