#requires -Version 7.0
param([string]$OutputDirectory = 'build\automation-dist', [string]$Python = '')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
. (Join-Path $PSScriptRoot 'scripts/build-environment.ps1')
if (-not $Python -and $usePrivateTools) { $Python = $privatePython }
if (-not $Python) { $Python = Join-Path $PSScriptRoot 'build\automation-venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw 'Missing helper environment. Run dependency preparation, or create build\automation-venv with py -3.11 -m venv and install src\automation\requirements.txt.'
}
& $Python -I -B -c 'import sys, PyInstaller; assert sys.version_info[:2] == (3, 11), "Python 3.11 required"; assert PyInstaller.__version__ == "6.16.0", "PyInstaller 6.16.0 required"; print("Helper toolchain: Python " + sys.version.split()[0] + ", PyInstaller " + PyInstaller.__version__)'
if ($LASTEXITCODE -ne 0) { throw 'Invalid helper environment: Python 3.11 and PyInstaller 6.16.0 are required. Recreate build\automation-venv with the pinned requirements.' }
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PSScriptRoot 'build\pyinstaller-cache'
New-Item -ItemType Directory -Path $env:PYINSTALLER_CONFIG_DIR -Force | Out-Null
# Keep the same Windows CRT set even when the machine PATH contains other SDKs.
$crt = @()
if ($usePrivateTools) {
    $dlls = @(Get-ChildItem -LiteralPath (Join-Path $toolRoot 'ucrt') -File -Filter '*.dll' |
        Where-Object { $_.Name -like 'api-ms-win-*.dll' -or $_.Name -eq 'ucrtbase.dll' })
    if ($dlls.Count -ne 43) { throw 'Incomplete private UCRT. Check scripts/verify_private_tools.py.' }
    foreach ($dll in $dlls) { $crt += @('--add-binary', ($dll.FullName + ';.')) }
}
& $python -I -B -m PyInstaller @crt --noconfirm --clean --onedir --windowed --name FlashLiteAutomation --icon (Join-Path $PSScriptRoot 'assets\helper.ico') --distpath $OutputDirectory --workpath build\automation-freeze --specpath build --exclude-module cv2 --exclude-module numpy --exclude-module PIL --exclude-module rapidocr_onnxruntime --exclude-module onnxruntime --exclude-module matplotlib --exclude-module scipy --exclude-module IPython --exclude-module pytest --exclude-module sympy src\automation\app.py
if ($LASTEXITCODE -ne 0) { throw 'Automation helper build failed.' }
Write-Output "Built helper in $OutputDirectory\FlashLiteAutomation. No game/UI test performed."
