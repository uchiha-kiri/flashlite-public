#requires -Version 7.0
param([string]$Output = 'FlashLite.exe', [switch]$RecorderOnly, [switch]$IndraVideoTest)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
. (Join-Path $PSScriptRoot 'scripts/build-environment.ps1')
$compilerDirectory = Join-Path $PSScriptRoot 'tools\mingw\bin'
$compiler = Join-Path $compilerDirectory 'gcc.exe'
$windres = Join-Path $compilerDirectory 'windres.exe'
foreach ($tool in @($compiler, $windres, (Join-Path $compilerDirectory 'objdump.exe'))) {
    if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) {
        throw "Missing build tool: $tool. Run dependency preparation before building."
    }
}
$env:PATH = $compilerDirectory + ';' + $env:PATH
$edition = @('-DFL_RECORDER_ONLY')
$resourceDefines = @()
if (-not $RecorderOnly) {
    $pythonExecutable = if ($usePrivateTools) { $privatePython } else { $env:FLASHLITE_PYTHON }
    $pythonArguments = if ($usePrivateTools) { @("-E", "-s", "-B") } else { @() }
    if (-not $pythonExecutable) {
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if ($launcher) {
            $pythonExecutable = $launcher.Source
            $pythonArguments = @('-3.11')
        } elseif (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'build\automation-venv\Scripts\python.exe') -PathType Leaf) {
            $pythonExecutable = Join-Path $PSScriptRoot 'build\automation-venv\Scripts\python.exe'
        } else {
            $fallback = Get-Command python -ErrorAction SilentlyContinue
            if ($fallback) { $pythonExecutable = $fallback.Source }
        }
    }
    if (-not $pythonExecutable -or -not (Get-Command $pythonExecutable -ErrorAction SilentlyContinue)) {
        throw 'Python 3.11 is required. Install the Windows Python launcher, or set FLASHLITE_PYTHON to a Python 3.11 executable.'
    }
    & $pythonExecutable @pythonArguments -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 11) else 1)'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 is required. Check py -3.11, or set FLASHLITE_PYTHON to a Python 3.11 executable.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_puzzle.py')
    if ($LASTEXITCODE -ne 0) { throw 'Could not compile the puzzle entry.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_broadcast_filter.py') --check
    if ($LASTEXITCODE -ne 0) { throw 'Broadcast filter does not match the bundled game modules.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_fingerprints.py') --check
    if ($LASTEXITCODE -ne 0) { throw 'Daily module fingerprints do not match the bundled modules.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_replay.py') --check
    if ($LASTEXITCODE -ne 0) { throw 'Replay and ninja aid payloads changed or are missing.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_exchange_inventory.py') --check
    if ($LASTEXITCODE -ne 0) { throw 'Exchange inventory payload changed or is missing.' }
    & $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/prepare_mail.py') --check
    if ($LASTEXITCODE -ne 0) { throw 'Mail payload changed or is missing.' }
    $edition = @('src/native_gates.c','src/native_compat.c','src/module_maintenance.c','src/local_assets.c','src/local_assets_ui.c','src/battle_replay.c','src/replay_player.c','-ladvapi32','-lbcrypt','-lz','-luuid')
    $resourceDefines = @('-D','FL_REPLAY_RESOURCE')
}
if ($IndraVideoTest) {
    if ($RecorderOnly -or $Output -eq 'FlashLite.exe') { throw 'Use a separate executable for the Indra playback test.' }
    foreach ($name in @('battle.swf','indra-1x.flv','indra-2x.flv','indra-4x.flv')) {
        if (-not (Test-Path -LiteralPath (Join-Path 'build/indra-video-test' $name) -PathType Leaf)) {
            throw 'Run build/prepare_indra_video_test.py with the original local clip before compiling.'
        }
    }
    $edition += '-DFL_INDRA_VIDEO_TEST'
    $resourceDefines += @('-D','FL_INDRA_VIDEO_TEST')
}
$resource = if ($RecorderOnly) { 'build/app-resource-recorder.o' } elseif ($IndraVideoTest) {
    'build/app-resource-indra-test.o'
} else { 'build/app-resource.o' }
& $windres -I assets @resourceDefines assets/app.rc $resource
if ($LASTEXITCODE -ne 0) { throw 'Manifest resource compilation failed.' }
# All CEF child roles use this x64 executable. PPAPI uses Chromium native view scaling.
# Do not compile the NPAPI zoom shim or the old x86 import library.
# GCC's emulated TLS also uses winpthread: static-libgcc alone is insufficient.
& $compiler -D_WIN32_WINNT=0x0601 -std=gnu11 -O2 -Wall -Wextra -Wno-misleading-indentation -Wno-missing-field-initializers -Werror=implicit-function-declaration -Werror=incompatible-pointer-types -Werror=pointer-to-int-cast -Werror=int-to-pointer-cast -Ivendor/cef -Ivendor src/account_state.c src/plugin_binding.c src/frame_rate.c src/frame_log.c src/main.c src/battle_background.c @edition src/world_background.c src/player_visibility.c src/speed.c src/memory_policy.c src/flash_gc.c src/telemetry_reader.c src/user_store.c src/account_ui.c src/shell.c src/shortcuts.c src/audio.c src/input_macro.c src/automation.c src/diagnostics.c src/flash_versions.c $resource -o $Output -mwindows -static -static-libgcc -lcomdlg32 -lshlwapi -lshell32 -lole32 -lgdi32 -lpsapi -lwinmm -lcomctl32 -lcrypt32 -lversion -lws2_32 -lwinhttp
if ($LASTEXITCODE -ne 0) { throw 'FlashLite compilation failed.' }
& (Join-Path $PSScriptRoot 'build\check-portable-imports.ps1') -Executable $Output
Write-Output "Built x64 $Output. Runtime/game tests have not been run."
