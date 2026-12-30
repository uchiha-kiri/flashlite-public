# Local distribution uses private Python with PyInstaller and Tcl/Tk, without a venv redirect.
$toolRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'tools'
$privatePython = Join-Path $toolRoot 'python/python.exe'
$usePrivateTools = (Test-Path -LiteralPath (Join-Path $toolRoot 'environment.sha256.json')) -or
                   (Test-Path -LiteralPath $privatePython -PathType Leaf)
if ($usePrivateTools) {
    foreach ($tree in 'python','jdk','asc','mingw','ffdec','ucrt') {
        $item = Get-Item -LiteralPath (Join-Path $toolRoot $tree) -Force -ErrorAction Stop
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "External dependency link prohibited: $tree" }
    }
    foreach ($relative in 'python/python.exe','jdk/bin/java.exe','jdk/bin/javac.exe','asc/asc.jar','mingw/bin/gcc.exe','ffdec/ffdec.jar','ucrt/ucrtbase.dll') {
        if (-not (Test-Path -LiteralPath (Join-Path $toolRoot $relative) -PathType Leaf)) {
            throw "Incomplete local build environment: tools/$relative"
        }
    }
}
