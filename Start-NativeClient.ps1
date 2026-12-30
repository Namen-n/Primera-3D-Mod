param(
    [string]$Server = 'byond://127.0.0.1:1337',
    [string]$ByondBin = '',
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$compatibility = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'compatibility.json') -Raw | ConvertFrom-Json

function Confirm-Client([string]$Directory) {
    foreach ($entry in $compatibility.sha256.PSObject.Properties) {
        $path = Join-Path $Directory $entry.Name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing $($entry.Name) in $Directory" }
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $entry.Value) {
            throw "Unsupported BYOND binary: $($entry.Name). Expected $($compatibility.byondVersion) x86."
        }
    }
}

if (-not $ByondBin) {
    $candidates = @()
    if ($env:PRIMERA_BYOND_BIN) { $candidates += $env:PRIMERA_BYOND_BIN }
    if ($env:BS220_BYOND_BIN) { $candidates += $env:BS220_BYOND_BIN }
    $savedBin = Join-Path $PSScriptRoot 'byond-path.txt'
    if (Test-Path -LiteralPath $savedBin -PathType Leaf) {
        $candidates += (Get-Content -LiteralPath $savedBin -Encoding UTF8 -First 1)
    }
    $candidates += @(
        (Join-Path $PSScriptRoot 'byond\bin'),
        (Join-Path $PSScriptRoot 'byond-516.1694\bin'),
        (Join-Path $PSScriptRoot '..\research\byond-516.1694\byond\byond\bin')
    )
    foreach ($folder in ([Environment]::GetFolderPath('ProgramFilesX86'), $env:ProgramFiles, $env:LOCALAPPDATA)) {
        if ($folder) { $candidates += Join-Path $folder 'BYOND\bin' }
    }
    $fromPath = Get-Command dreamseeker.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($fromPath) { $candidates += (Split-Path -Parent $fromPath.Source) }
    foreach ($candidate in $candidates) {
        if (-not $candidate) { continue }
        try {
            Confirm-Client $candidate
            $ByondBin = (Resolve-Path -LiteralPath $candidate).Path
            break
        } catch { continue }
    }
    if (-not $ByondBin) { throw 'BYOND 516.1694 not found. Pass -ByondBin or set PRIMERA_BYOND_BIN.' }
} else {
    Confirm-Client $ByondBin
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
