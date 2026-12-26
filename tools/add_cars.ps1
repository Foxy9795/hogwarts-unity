# Import every model in Incoming/cars into Assets/Resources/Cars and rebuild the street so driveways use them.
#   powershell -File tools/add_cars.ps1 [-Flip]
param([switch]$Flip)
$root = (Resolve-Path "$PSScriptRoot\..").Path
$blender = "$root\tools\blender_dl\blender-4.2.9-windows-x64\blender.exe"
Get-ChildItem "$root\Incoming\cars" -Include *.glb,*.gltf,*.fbx,*.obj -Recurse | ForEach-Object {
  $args = @('-b', '-P', "$root\tools\blender\import_car.py", '--', $_.FullName)
  if ($Flip) { $args += '--flip' }
  & $blender @args | Select-String 'exported|Error'
}
& $blender -b -P "$root\tools\blender\privet.py" | Select-String 'exported|Error|Traceback'
Write-Host 'Done. In Unity run Hogwarts > Rebuild Art, then Play.'
