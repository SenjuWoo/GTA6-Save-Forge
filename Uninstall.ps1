# Removes the PATH launcher and the agent skill. Your workspace (presets you made, previews) is kept.
$ErrorActionPreference = 'Stop'
$binDir = Join-Path $env:LOCALAPPDATA 'GTA6SaveForge\bin'
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = ($userPath -split ';') | Where-Object { $_ -and $_ -ne $binDir }
[Environment]::SetEnvironmentVariable('Path', ($parts -join ';'), 'User')
Remove-Item -Recurse -Force (Join-Path $env:LOCALAPPDATA 'GTA6SaveForge') -ErrorAction SilentlyContinue
foreach ($t in @((Join-Path $env:USERPROFILE '.claude\skills\gta6-save-forge'), (Join-Path $env:USERPROFILE '.agents\skills\gta6-save-forge'))) {
  if (Test-Path $t) { Remove-Item -Recurse -Force $t; Write-Host "removed $t" }
}
Write-Host 'Uninstalled the launcher and skill. Delete this folder to remove the rest.'
