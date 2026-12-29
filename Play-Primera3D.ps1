#requires -Version 5.1
<#
    Запуск 3D-мода SS13 (Primera / BYOND 516.1694) и подключение к уже существующему серверу.

    Лаунчер не запускает никакой сервер. Он спрашивает адрес сервера (byond://хост:порт),
    запоминает введённые адреса в servers.txt и запускает клиент DreamSeeker с внедрённым
    модом через Start-NativeClient.ps1.

    Примеры:
        .\Play-Primera3D.ps1
        .\Play-Primera3D.ps1 -Server byond://host:port
        .\Play-Primera3D.ps1 -Server byond://host:port -ByondBin 'D:\BYOND\bin'
#>
[CmdletBinding()]
param(
    [string]$Server = '',
    [string]$ByondBin = ''
)

$ErrorActionPreference = 'Stop'
$modRoot = $PSScriptRoot
$historyFile = Join-Path $modRoot 'servers.txt'
$modelSettings = Join-Path $modRoot 'structure-models.ini'
$maxHistory = 10

function Test-ServerUrl([string]$Value) {
    return $Value -match '^byond://[A-Za-z0-9.:\-]+$'
}

function Normalize-ServerUrl([string]$Value) {
    $v = "$Value".Trim()
    if ($v -and $v -notmatch '^[A-Za-z][A-Za-z0-9+.\-]*://') { $v = 'byond://' + $v }
    return $v
}

function Read-History {
    if (-not (Test-Path -LiteralPath $historyFile)) { return @() }
    return @(Get-Content -LiteralPath $historyFile -ErrorAction SilentlyContinue |
        ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

function Save-History([string[]]$Items) {
    try { Set-Content -LiteralPath $historyFile -Value $Items -Encoding ascii } catch { }
}

function Show-ErrorBox([string]$Message) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [void][System.Windows.Forms.MessageBox]::Show($Message, 'SS13 3D - Primera',
            [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error)
    } catch {
        Write-Host "Ошибка запуска: $Message" -ForegroundColor Red
    }
}

function Select-ServerInteractive([string]$Initial, [string[]]$History) {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    [System.Windows.Forms.Application]::EnableVisualStyles()

    $form = New-Object System.Windows.Forms.Form
    $form.Text = 'SS13 3D - Primera: подключение к серверу'
    $form.StartPosition = 'CenterScreen'
    $form.TopMost = $true
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.ClientSize = New-Object System.Drawing.Size(540, 218)
    $form.Font = New-Object System.Drawing.Font('Segoe UI', 10)
    try { $form.Icon = New-Object System.Drawing.Icon((Join-Path $modRoot 'ss13_3d.ico')) } catch { }

    $label = New-Object System.Windows.Forms.Label
    $label.Text = 'Адрес сервера, к которому подключиться:'
    $label.AutoSize = $true
    $label.Location = New-Object System.Drawing.Point(16, 14)

    $combo = New-Object System.Windows.Forms.ComboBox
    $combo.Location = New-Object System.Drawing.Point(16, 42)
    $combo.Size = New-Object System.Drawing.Size(508, 28)
    $combo.DropDownStyle = [System.Windows.Forms.ComboBoxStyle]::DropDown
    $combo.AutoCompleteMode = [System.Windows.Forms.AutoCompleteMode]::SuggestAppend
    $combo.AutoCompleteSource = [System.Windows.Forms.AutoCompleteSource]::ListItems
    foreach ($item in $History) { [void]$combo.Items.Add($item) }
    $combo.Text = $Initial

    $hint = New-Object System.Windows.Forms.Label
    $hint.Text = 'Например: byond://game.example.com:1337  (префикс byond:// можно не писать)'
    $hint.AutoSize = $true
    $hint.ForeColor = [System.Drawing.SystemColors]::GrayText
    $hint.Font = New-Object System.Drawing.Font('Segoe UI', 9)
    $hint.Location = New-Object System.Drawing.Point(16, 76)

    $models = New-Object System.Windows.Forms.CheckBox
    $models.Text = '3D-модели структур и техники (F9 в первом лице)'
    $models.AutoSize = $true
    $models.Location = New-Object System.Drawing.Point(18, 105)
    $models.Checked = $true
    $facePlayer = New-Object System.Windows.Forms.CheckBox
    $facePlayer.Text = 'Поворачивать технику и шкафы лицом к игроку'
    $facePlayer.AutoSize = $true
    $facePlayer.Location = New-Object System.Drawing.Point(38, 132)
    if (Test-Path -LiteralPath $modelSettings) {
        $settings = Get-Content -LiteralPath $modelSettings -Raw
        $models.Checked = -not ($settings -match '(?im)^\s*Enabled\s*=\s*0\s*$')
        $facePlayer.Checked = [bool]($settings -match '(?im)^\s*FacePlayer\s*=\s*1\s*$')
    }
    $facePlayer.Enabled = $models.Checked
    $models.Add_CheckedChanged({ $facePlayer.Enabled = $models.Checked })

    $ok = New-Object System.Windows.Forms.Button
    $ok.Text = 'Подключиться'
    $ok.Location = New-Object System.Drawing.Point(382, 172)
    $ok.Size = New-Object System.Drawing.Size(142, 32)
    $ok.DialogResult = [System.Windows.Forms.DialogResult]::OK

    $cancel = New-Object System.Windows.Forms.Button
    $cancel.Text = 'Отмена'
    $cancel.Location = New-Object System.Drawing.Point(274, 172)
    $cancel.Size = New-Object System.Drawing.Size(100, 32)
    $cancel.DialogResult = [System.Windows.Forms.DialogResult]::Cancel

    $form.AcceptButton = $ok
    $form.CancelButton = $cancel
    $form.Controls.AddRange(@($label, $combo, $hint, $models, $facePlayer, $ok, $cancel))
    $form.Add_Shown({
        $form.Activate()
        [void]$combo.Focus()
        $combo.SelectionStart = $combo.TextLength
        $combo.SelectionLength = 0
    })

    while ($true) {
        if ($form.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
            $form.Dispose()
            return $null
        }
        $value = Normalize-ServerUrl $combo.Text
        if (Test-ServerUrl $value) {
            Set-Content -LiteralPath $modelSettings -Encoding ascii -Value @(
                '[Models]', ('Enabled=' + [int]$models.Checked), ('FacePlayer=' + [int]$facePlayer.Checked))
            $form.Dispose()
            return $value
        }
        [void][System.Windows.Forms.MessageBox]::Show($form,
            "Адрес должен быть вида byond://хост:порт`n`nНапример: byond://game.example.com:1337",
            'SS13 3D - Primera', [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Warning)
    }
}

try {
    $history = @(Read-History)
    if (-not $Server) {
        $initial = if ($history.Count -gt 0) { $history[0] } else { '' }
        $Server = Select-ServerInteractive -Initial $initial -History $history
        if (-not $Server) { exit 0 }
    } else {
        $Server = Normalize-ServerUrl $Server
    }
    if (-not (Test-ServerUrl $Server)) {
        throw "Адрес сервера должен быть вида byond://хост:порт, получено: $Server"
    }

    $projectRoot = Split-Path -Parent $modRoot
    $clientScript = Join-Path $modRoot 'Start-NativeClient.ps1'
    if (-not (Test-Path -LiteralPath $clientScript)) { throw "Не найден $clientScript" }

    if (-not $ByondBin) {
        $savedBin = Join-Path $modRoot 'byond-path.txt'
        $compat = Get-Content -LiteralPath (Join-Path $modRoot 'compatibility.json') -Raw | ConvertFrom-Json
        $candidates = @()
        if ($env:PRIMERA_BYOND_BIN) { $candidates += $env:PRIMERA_BYOND_BIN }
        if (Test-Path -LiteralPath $savedBin) { $candidates += (Get-Content -LiteralPath $savedBin -Encoding UTF8 -First 1) }
        $candidates += @(
            (Join-Path $modRoot 'byond\bin'),
            (Join-Path $projectRoot 'research\byond-516.1694\byond\byond\bin')
        )
        foreach ($folder in @(${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:LOCALAPPDATA)) {
            if ($folder) { $candidates += Join-Path $folder 'BYOND\bin' }
        }
        $fromPath = Get-Command dreamseeker.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($fromPath) { $candidates += (Split-Path -Parent $fromPath.Source) }
        foreach ($candidate in $candidates) {
            if (-not $candidate) { continue }
            $exe = Join-Path $candidate 'dreamseeker.exe'
            if ((Test-Path -LiteralPath $exe -PathType Leaf) -and
                (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -eq $compat.sha256.'dreamseeker.exe') {
                $ByondBin = (Resolve-Path -LiteralPath $candidate).Path
                break
            }
        }
        if (-not $ByondBin) {
            Add-Type -AssemblyName System.Windows.Forms
            $pick = New-Object System.Windows.Forms.OpenFileDialog
            $pick.Title = 'Выберите dreamseeker.exe из папки bin установленного BYOND 516.1694'
            $pick.Filter = 'Клиент BYOND (dreamseeker.exe)|dreamseeker.exe'
            try {
                if ($pick.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { return }
                $ByondBin = Split-Path -Parent $pick.FileName
                & $clientScript -ByondBin $ByondBin -CheckOnly
                Set-Content -LiteralPath $savedBin -Value $ByondBin -Encoding UTF8
            } finally {
                $pick.Dispose()
            }
        }
    }

    $newHistory = @($Server) + @($history | Where-Object { $_ -ne $Server })
    Save-History ([string[]]@($newHistory | Select-Object -First $maxHistory))

    $before = @(Get-Process -Name 'dreamseeker' -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })

    Write-Host "[SS13 3D] Подключение к $Server"
    & $clientScript -ByondBin $ByondBin -Server $Server

    $clientPid = $null
    foreach ($attempt in 1..50) {
        $new = @(Get-Process -Name 'dreamseeker' -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id })
        if ($new.Count -gt 0) { $clientPid = $new[0].Id; break }
        Start-Sleep -Milliseconds 200
    }
    if ($clientPid) {
        Write-Host "[SS13 3D] Клиент DreamSeeker запущен (PID $clientPid)." -ForegroundColor Cyan
    }
} catch {
    Write-Host "Ошибка запуска: $($_.Exception.Message)" -ForegroundColor Red
    Show-ErrorBox $_.Exception.Message
    exit 1
}
