# Render headless screenshots from a MIRROR of the project, so it works while the Unity editor has the real project open.
#   powershell -File tools/shots.ps1 -Round v1 [-Filter name]
# Output: docs/shots/<Round>/*.png in the real project. The mirror's Library is kept between runs (only the first run is slow).
param([string]$Round = 'v1', [string]$Filter = '', [string]$Mirror = "$env:LOCALAPPDATA\hogwarts-mirror")
$ErrorActionPreference = 'Stop'
$src = (Resolve-Path "$PSScriptRoot\..").Path
$unity = 'C:\Program Files\Unity\Hub\Editor\6000.6.4f1\Editor\Unity.exe'
New-Item -ItemType Directory -Force $Mirror | Out-Null
robocopy $src $Mirror /MIR /XD Library Logs Temp obj .git blender_dl docs Incoming /XF *.log /NFL /NDL /NJH /NJS /NP | Out-Null
$args = @('-batchmode', '-projectPath', "`"$Mirror`"", '-executeMethod', 'Hogwarts.EditorTools.ShotTour.RunBatch', '-shotRound', $Round, '-logFile', "`"$Mirror\shots.log`"")
if ($Filter) { $args += @('-shotFilter', $Filter) }
$p = Start-Process $unity -ArgumentList $args -PassThru -Wait
Write-Host "unity exit $($p.ExitCode)"
$out = "$Mirror\docs\shots\$Round"
if (Test-Path $out) { New-Item -ItemType Directory -Force "$src\docs\shots\$Round" | Out-Null; Copy-Item "$out\*.png" "$src\docs\shots\$Round" -Force; Get-ChildItem "$src\docs\shots\$Round" | Select-Object -ExpandProperty Name }
Select-String -Path "$Mirror\shots.log" -Pattern 'error CS|\[Shots\]|Exception|NullReference' | Select-Object -First 12 | ForEach-Object { $_.Line }
