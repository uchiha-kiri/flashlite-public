#requires -Version 7.0
param([Parameter(Mandatory=$true)][string]$Executable)
$ErrorActionPreference = 'Stop'
$objdump = Join-Path (Split-Path -Parent $PSScriptRoot) 'tools\mingw\bin\objdump.exe'
if (-not (Test-Path -LiteralPath $objdump -PathType Leaf)) {
    throw "Missing PE inspection tool: $objdump. Run dependency preparation before building."
}
$resolved = (Resolve-Path -LiteralPath $Executable).Path
$headers = @(& $objdump -p $resolved 2>&1)
if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect executable imports.' }
if (-not ($headers -match 'file format pei-x86-64')) { throw 'Portable entry must be Windows x64.' }
# The entry is intentionally self-contained apart from Windows components.
# In particular, TLS must not silently pull libwinpthread from a developer PATH.
$windows = @('advapi32.dll','bcrypt.dll','comctl32.dll','comdlg32.dll','crypt32.dll','gdi32.dll',
 'kernel32.dll','msvcrt.dll','ole32.dll','oleaut32.dll','psapi.dll','shell32.dll',
 'shlwapi.dll','user32.dll','version.dll','winmm.dll','winhttp.dll','ws2_32.dll')
$imports = @($headers | ForEach-Object { if ($_ -match 'DLL Name:\s*(\S+)') { $Matches[1].ToLowerInvariant() } })
if (-not $imports.Count) { throw 'Executable import list was empty.' }
$unexpected = @($imports | Where-Object { $_ -notin $windows })
if ($unexpected.Count) { throw ('Unbundled/non-system entry dependencies: ' + ($unexpected -join ', ')) }
Write-Output ('Portable x64 entry imports verified: ' + ($imports -join ', '))
