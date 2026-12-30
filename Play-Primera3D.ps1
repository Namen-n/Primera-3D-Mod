#requires -Version 5.1
# SPDX-License-Identifier: AGPL-3.0-only
# Совместимость с ярлыками из исходной сборки. Игрокам достаточно Primera-3D.exe.
[CmdletBinding()]
param([string]$Server = '', [string]$ByondBin = '')

$ErrorActionPreference = 'Stop'
try {
    if ($Server) {
        $Server = $Server.Trim()
        if ($Server -notmatch '^[A-Za-z][A-Za-z0-9+.\-]*://') { $Server = 'byond://' + $Server }
        & (Join-Path $PSScriptRoot 'Start-NativeClient.ps1') -ByondBin $ByondBin -Server $Server
        return
    }
    $exe = Join-Path $PSScriptRoot 'bin\Primera-3D.exe'
    if (-not (Test-Path -LiteralPath $exe)) { throw 'Сначала соберите лаунчер командой build-launcher.cmd.' }
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $exe
    $start.WorkingDirectory = $PSScriptRoot
    $start.UseShellExecute = $false
    if ($ByondBin) { $start.EnvironmentVariables['PRIMERA_BYOND_BIN'] = (Resolve-Path -LiteralPath $ByondBin).Path }
    [void][Diagnostics.Process]::Start($start)
} catch {
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message, 'Primera 3D')
    exit 1
}
