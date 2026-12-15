[CmdletBinding()]
param(
  [switch]$SkipTests,
  [switch]$DryRun,
  [switch]$NoAgentIntegration,
  [switch]$NoPath
)
# Optional: a venv, the gta6forge command on PATH and the agent skill. START-HERE.bat works without any of it.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }
$binDir = Join-Path $env:LOCALAPPDATA 'GTA6SaveForge\bin'
$launcher = Join-Path $binDir 'gta6forge.cmd'
$skillSrc = Join-Path $root 'skills\gta6-save-forge'
$skillTargets = @(
  (Join-Path $env:USERPROFILE '.claude\skills'),
  (Join-Path $env:USERPROFILE '.agents\skills')
) | Where-Object { Test-Path $_ }

Write-Host '== GTA 6 Save Forge install =='
if ($DryRun) {
  Write-Host 'Dry run: nothing will be changed.'
  Write-Host "  venv:     $root\.venv"
  if (-not $NoPath) { Write-Host "  launcher: $launcher (added to the user PATH)" }
  if (-not $NoAgentIntegration) { foreach ($t in $skillTargets) { Write-Host "  agent skill: $t\gta6-save-forge" } }
  return
}

$py = Get-Command python -ErrorAction SilentlyContinue
$sgPy = Join-Path $env:LOCALAPPDATA 'Programs\Save Garage\app\python\python.exe'
if ($py) {
  # build the venv from the base interpreter, never from another tool's venv that happens to be first on PATH
  $basePy = (& $py.Source -c 'import sys; print(getattr(sys, "_base_executable", sys.executable))').Trim()
  if (-not $basePy -or -not (Test-Path -LiteralPath $basePy)) { $basePy = $py.Source }
  & $basePy -m venv (Join-Path $root '.venv')
  $venvPy = Join-Path $root '.venv\Scripts\python.exe'
  & $venvPy -m pip install --quiet --disable-pip-version-check -e $root
  if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }
  $runPy = $venvPy
} elseif (Test-Path $sgPy) {
  Write-Host "No Python on PATH: the launcher will use Save Garage's own Python."
  $runPy = $sgPy
} else {
  throw 'Need Python 3.10+ on PATH, or Save Garage installed (it brings its own Python).'
}
if (-not $SkipTests) {
  $env:PYTHONPATH = Join-Path $root 'src'
  & $runPy (Join-Path $root 'tests\run_tests.py')
  if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
}
if (-not $NoPath) {
  # a new top-level folder in LOCALAPPDATA lands in a private copy when this runs inside a packaged (MSIX) app
  $probe = Join-Path $env:LOCALAPPDATA ('g6f-probe-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
  New-Item -ItemType Directory -Force -Path $probe | Out-Null
  $redirected = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Packages\*\LocalCache\Local') -Directory -ErrorAction SilentlyContinue |
    Where-Object { Test-Path (Join-Path $_.FullName (Split-Path $probe -Leaf)) }
  Remove-Item -Force -Recurse $probe -ErrorAction SilentlyContinue
  $top = Join-Path $env:LOCALAPPDATA 'GTA6SaveForge'
  if ($redirected -and -not (Test-Path $top)) {
    Invoke-CimMethod Win32_Process -MethodName Create -Arguments @{ CommandLine = "cmd /c mkdir `"$binDir`"" } | Out-Null
    Start-Sleep -Milliseconds 800
  }
  New-Item -ItemType Directory -Force -Path $binDir | Out-Null
  $launcherText = "@echo off`r`ncall `"$root\gta6forge.cmd`" %*`r`nexit /b %ERRORLEVEL%`r`n"
  [IO.File]::WriteAllText($launcher, $launcherText, [Text.Encoding]::ASCII)
  $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
  if (($userPath -split ';') -notcontains $binDir) {
    [Environment]::SetEnvironmentVariable('Path', ($userPath.TrimEnd(';') + ';' + $binDir), 'User')
    Write-Host "added $binDir to the user PATH (open a new terminal)"
  }
}
if (-not $NoAgentIntegration) {
  foreach ($t in $skillTargets) {
    $dst = Join-Path $t 'gta6-save-forge'
    if (Test-Path $dst) {
      $bak = Join-Path $env:TEMP ('gta6forge-skill-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
      Copy-Item -Recurse -Force $dst $bak
      Remove-Item -Recurse -Force $dst
    }
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Copy-Item -Recurse -Force (Join-Path $skillSrc '*') $dst
    Write-Host "agent skill installed: $dst"
  }
}
Write-Host 'Done. Double-click START-HERE.bat, or in a new terminal: gta6forge doctor'
