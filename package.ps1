#requires -Version 7.0
param(
    [string]$Executable = 'FlashLite.exe',
    [string]$ReleaseName = ('FlashLite-shared-preview-' + (Get-Date -Format 'yyyyMMdd-HHmmss')),
    [string]$AutomationDirectory = 'build\automation-dist\FlashLiteAutomation',
    [string]$LocalAssetsRoot = '',
    [switch]$CandidateModules,
    [switch]$RecorderOnly
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
. (Join-Path $PSScriptRoot 'scripts/build-environment.ps1')
if ($ReleaseName -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]+$') { throw 'Invalid release name.' }
$releaseRoot = Join-Path $PSScriptRoot ('release\' + $ReleaseName)
$packageRoot = Join-Path $releaseRoot 'FlashLite'
$zipPath = Join-Path $PSScriptRoot ('release\' + $ReleaseName + '.zip')
if ((Test-Path -LiteralPath $releaseRoot) -or (Test-Path -LiteralPath $zipPath)) { throw 'Release already exists.' }
& (Join-Path $PSScriptRoot 'build\check-portable-imports.ps1') -Executable $Executable
# Positive allowlist: never enumerate/copy user profiles, build files, backups or logs.
$files = @(
 'FlashLite.ini','assets\app.ico','其他玩家显示试验说明.txt',
 'assets\characters\sakura.png','assets\characters\ino.png','assets\characters\tsunade.png',
 'assets\backdrops\volume-28.png',
 'tests\flash-test.html','tests\clock-demo.swf',
 'licenses\CEF78-x64-LICENSE.txt','licenses\CEF78-x64-README.txt',
 'licenses\第三方组件说明.txt','licenses\CleanFlash-SOURCE.txt','licenses\Naruto-Art-SOURCE.txt','licenses\SharedHost-SOURCES.txt',
 'assets\battle-background\background.png','assets\battle-background\使用说明.txt',
 'runtime\flash\pepflashplayer64_34_0_0_376.dll','runtime\flash\manifest.json'
)
$cefFiles = @('libcef.dll','chrome_elf.dll','d3dcompiler_47.dll','icudtl.dat','libEGL.dll','libGLESv2.dll','natives_blob.bin','snapshot_blob.bin','v8_context_snapshot.bin','pak\cef.pak','pak\cef_100_percent.pak','pak\cef_200_percent.pak','pak\cef_extensions.pak','pak\devtools_resources.pak','pak\zh-CN.pak','pak\en-US.pak','swiftshader\libEGL.dll','swiftshader\libGLESv2.dll')
foreach ($file in $cefFiles) { $files += 'runtime\cef\' + $file }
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
    $files += @('快速使用说明.txt','assets\start.html','assets\helper.ico','日常任务试用说明.txt','共享版说明.txt','licenses\Automation-SOURCES.txt','assets\automation\quiz_db.json',
        'assets\formation\index.html','assets\formation\style.css','assets\formation\formation.js','assets\formation\catalog.js')
    $files += @('assets\automation\avatar.png','assets\themes\leaf-banner.png','assets\themes\classic-banner.png',
        'assets\themes\leaf-banner@2x.png','assets\themes\classic-banner@2x.png')
    # Only checked SWF/stamp pairs go in the full package.
    $packageArgs = @('--package-files')
    if ($CandidateModules) { $packageArgs += '--from-candidates' }
    $compatFiles = @(& $pythonExecutable @pythonArguments (Join-Path $PSScriptRoot 'build/native-daily/refresh_modules.py') @packageArgs)
    if ($LASTEXITCODE -ne 0) { throw 'Module compatibility files failed validation.' }
    $files += $compatFiles
    if (-not (Test-Path -LiteralPath $AutomationDirectory -PathType Container)) {
        throw "Missing built daily helper directory: $AutomationDirectory. Run build-automation.ps1 before packaging."
    }
    $automationRoot = (Resolve-Path -LiteralPath $AutomationDirectory).Path
    if (-not (Test-Path -LiteralPath (Join-Path $automationRoot 'FlashLiteAutomation.exe') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $automationRoot '_internal\base_library.zip') -PathType Leaf)) {
        throw 'Missing built daily helper.'
    }
}
foreach ($file in (@($Executable,'assets\start.html') + $files)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing package input: $file" }
}
New-Item -ItemType Directory -Path $packageRoot | Out-Null
Copy-Item -LiteralPath $Executable -Destination (Join-Path $packageRoot 'FlashLite.exe')
foreach ($file in $files) {
    $packagePath = $file
    if ($CandidateModules -and -not $RecorderOnly -and $file -in $compatFiles) {
        $packagePath = Join-Path 'assets/native-daily' (Split-Path -Leaf $file)
    }
    $destination = Join-Path $packageRoot $packagePath
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    Copy-Item -LiteralPath $file -Destination $destination
}
$usagePath = Join-Path $packageRoot '使用说明.txt'
if ($RecorderOnly) {
    $recorderHome = Get-Content -LiteralPath 'assets\start.html' -Raw -Encoding utf8
    $recorderHome = $recorderHome -replace '(?s)<!-- full-only -->.*?<!-- /full-only -->', ''
    $recorderHome = $recorderHome -replace ' hidden data-recorder-only', ''
    if ($recorderHome -match '日常任务|任务课程表|完整助手' -or $recorderHome -notmatch '录制') { throw 'Recorder home isolation failed' }
    Set-Content -LiteralPath (Join-Path $packageRoot 'assets\start.html') -Value $recorderHome -Encoding utf8
    @'
FlashLite 键鼠录制版

在首页或工具栏「主题」选择木叶手记、简约白或原游戏风格。窄窗口可打开「更多 → 界面主题」。

1. 完整解压到新文件夹，双击 FlashLite.exe。
2. 登录游戏，点击工具栏「键鼠」，开始录制。
3. 按 F8 停止，然后在同一账号、同一游戏画面开始重放。可以设置重放次数和间隔。
录制内容保存在本次运行的内存中，退出程序后清空。
'@ | Set-Content -LiteralPath $usagePath -Encoding utf8
} else {
    Copy-Item -LiteralPath '打包说明.txt' -Destination $usagePath
    $helperDestination = Join-Path $packageRoot 'runtime\automation'
    New-Item -ItemType Directory -Path $helperDestination -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $automationRoot 'FlashLiteAutomation.exe') -Destination $helperDestination
    Copy-Item -LiteralPath (Join-Path $automationRoot '_internal') -Destination $helperDestination -Recurse
}
if (-not $RecorderOnly) {
    Copy-Item -LiteralPath '本地素材说明.txt' -Destination $packageRoot
}
& {
    $configPath = Join-Path $packageRoot 'FlashLite.ini'
    $config = Get-Content -LiteralPath $configPath -Raw -Encoding utf8
    if ($LocalAssetsRoot -and -not $RecorderOnly) {
        $assetRoot = (Resolve-Path -LiteralPath $LocalAssetsRoot).Path
        if ($assetRoot.Contains("`r") -or $assetRoot.Contains("`n")) { throw 'Invalid asset directory.' }
        if (-not (Test-Path -LiteralPath (Join-Path $assetRoot 'files') -PathType Container) -or
            -not (Test-Path -LiteralPath (Join-Path $assetRoot 'local-assets-v1.tsv') -PathType Leaf)) {
            throw 'Missing local asset files or index.'
        }
        $config = [regex]::Replace($config,'(?m)^ArchiveDirectory=.*$', [System.Text.RegularExpressions.MatchEvaluator]{ param($match) 'ArchiveDirectory=' + $assetRoot })
    } else {
        $config = [regex]::Replace($config,'(?m)^Enabled=.*$', 'Enabled=0')
        $config = [regex]::Replace($config,'(?m)^ArchiveDirectory=.*$', 'ArchiveDirectory=')
    }
    # Win32 profile APIs reliably read Chinese paths from UTF-16 INI files.
    Set-Content -LiteralPath $configPath -Value $config -Encoding unicode
}
$manifest = @(Get-ChildItem -LiteralPath $packageRoot -Recurse -File | Sort-Object FullName | ForEach-Object {
    [ordered]@{path=$_.FullName.Substring($packageRoot.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
})
$manifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $packageRoot 'files.sha256.json') -Encoding utf8
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($packageRoot,$zipPath,[IO.Compression.CompressionLevel]::Optimal,$true)
[pscustomobject]@{Folder=$packageRoot;Zip=$zipPath;Bytes=(Get-Item -LiteralPath $zipPath).Length;SHA256=(Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash}
