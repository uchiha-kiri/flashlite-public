#requires -Version 7.0
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'build-environment.ps1')
$python = if ($usePrivateTools) { $privatePython } else { Join-Path $root 'build/automation-venv/Scripts/python.exe' }
$hostExe = Join-Path $root 'FlashLite.exe'
$helper = Join-Path $root 'build/automation-dist/FlashLiteAutomation/FlashLiteAutomation.exe'
foreach ($file in @($python, $hostExe, $helper)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Missing build output/dependency: $file. Run prepare_dependencies.py, build.ps1 and build-automation.ps1 first."
    }
}
$scratch = Join-Path $root 'build/verification'
$oldLocal = $env:LOCALAPPDATA
$oldRoaming = $env:APPDATA
try {
    $env:LOCALAPPDATA = Join-Path $scratch 'local'
    $env:APPDATA = Join-Path $scratch 'roaming'
    New-Item -ItemType Directory -Path $env:LOCALAPPDATA,$env:APPDATA -Force | Out-Null
    & $python (Join-Path $root 'tests/verify_shared_host.py')
    if ($LASTEXITCODE -ne 0) { throw 'Local Flash integration test failed; see build/shared-host-verification.json.' }
    $report = Join-Path $scratch 'helper-selfcheck.json'
    $process = Start-Process -FilePath $helper -ArgumentList @('--selfcheck', ('"' + $report + '"')) -WorkingDirectory $root -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "Helper selfcheck failed: $report" }
    $check = Get-Content -LiteralPath $report -Raw -Encoding utf8 | ConvertFrom-Json
    if ($check.ok -ne $true) { throw 'Helper selfcheck did not report success.' }
    Write-Output ('Helper selfcheck passed: {0} operations, {1} questions, Tcl {2}' -f $check.operations,$check.questions,$check.tcl)
    Write-Output 'Build verification passed using isolated local profiles; no game login performed.'
} finally {
    $env:LOCALAPPDATA = $oldLocal
    $env:APPDATA = $oldRoaming
}
