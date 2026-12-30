#requires -Version 7.0
param(
    [string]$Executable = '',
    [ValidateRange(1, 600)][double]$TimeoutSeconds = 80,
    [switch]$PrepareOnly
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'build-environment.ps1')
$python = if ($usePrivateTools) { $privatePython } else { Join-Path $root 'build/automation-venv/Scripts/python.exe' }
$gcc = Join-Path $root 'tools/mingw/bin/gcc.exe'
if (-not $Executable) {
    $Executable = Join-Path $root 'FlashLite.exe'
} else {
    $Executable = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Executable)
}
foreach ($file in @($python, $gcc)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Missing dependency: $file. Run scripts/prepare_dependencies.py first."
    }
}
if (-not $PrepareOnly -and -not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
    throw "Missing product executable: $Executable. Run build.ps1 or specify -Executable."
}
$testExecutable = Join-Path $root 'build/test_local_assets.exe'
New-Item -ItemType Directory -Path (Join-Path $root 'build') -Force | Out-Null
Push-Location -LiteralPath $root
try {
    & $python -B -X utf8 -c 'import sys, psutil; assert sys.version_info[:2] == (3, 11), "Python 3.11 required"'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 with psutil is required. Run dependency preparation.' }

    Write-Output 'Compiling and running standalone native local-asset tests (no GUI or network).'
    $compilerArgs = @(
        '-D_WIN32_WINNT=0x0601', '-std=gnu11', '-O2', '-Wall', '-Wextra',
        '-Wno-misleading-indentation', '-Wno-missing-field-initializers',
        '-Werror=implicit-function-declaration', '-Werror=incompatible-pointer-types',
        '-Werror=pointer-to-int-cast', '-Werror=int-to-pointer-cast',
        '-Ivendor/cef', '-Ivendor', 'tests/test_local_assets.c',
        '-o', $testExecutable, '-static', '-static-libgcc', '-ladvapi32'
    )
    & $gcc @compilerArgs
    if ($LASTEXITCODE -ne 0) { throw 'Native local-asset test compilation failed.' }
    & $testExecutable
    if ($LASTEXITCODE -ne 0) { throw 'Native local-asset tests failed; CEF regression was not started.' }

    Write-Output 'Running offline SQLite archive-index tests.'
    & $python -B -X utf8 -m unittest discover -s tests -p test_local_asset_index.py -v
    if ($LASTEXITCODE -ne 0) { throw 'Archive-index tests failed; CEF regression was not started.' }

    $integrationArgs = @('-B', '-X', 'utf8', 'tests/verify_local_assets.py', '--exe', $Executable,
        '--timeout', $TimeoutSeconds.ToString([Globalization.CultureInfo]::InvariantCulture))
    if ($PrepareOnly) {
        $integrationArgs += '--prepare-only'
        Write-Output 'Preparing the self-authored Flash fixture without starting FlashLite.'
    } else {
        Write-Output 'Running hidden CEF + Flash tests with isolated profiles and loopback-only resources.'
    }
    & $python @integrationArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Local-asset integration verification failed; see build/local-assets-verification.json.'
    }
    if ($PrepareOnly) {
        Write-Output 'Local-asset standalone tests and fixture preparation passed; CEF was not started.'
    } else {
        Write-Output 'Local-asset verification passed; see build/local-assets-verification.json.'
    }
} finally {
    Pop-Location
}
