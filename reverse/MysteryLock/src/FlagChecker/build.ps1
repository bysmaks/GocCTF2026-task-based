param(
    [string]$Configuration = 'Release',
    [string]$Sequence = '118,93,135,130,135,84,92,94,110,118,111,82,136,110,118,93',
    [string]$Locale,
    [string]$NumberLocale,
    [string]$OutputExe,
    [switch]$SkipEmbed
)

$ErrorActionPreference = 'Stop'

function Resolve-VcVarsPath {
    $candidates = @(
        'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat',
        'C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat',
        'C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat',
        'C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }

    return $null
}

$flagCheckerRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$sourceDir = Join-Path $flagCheckerRoot 'src'
$buildDir = Join-Path $flagCheckerRoot 'build'
$objectDir = Join-Path $buildDir 'obj'
$sourcePath = Join-Path $sourceDir 'FlagChecker.cpp'
$headerPath = Join-Path $buildDir 'FlagCheckerData.generated.h'
$keyPath = Join-Path $buildDir 'key'
$objectPath = Join-Path $objectDir 'FlagChecker.obj'
$flagCheckerPath = if ([string]::IsNullOrWhiteSpace($OutputExe)) {
    Join-Path $buildDir 'FlagChecker.exe'
}
else {
    [System.IO.Path]::GetFullPath($OutputExe)
}

$toolsDir = Join-Path (Split-Path -Parent $flagCheckerRoot) 'tools'
$buildFlagBlobScript = Join-Path $toolsDir 'build_flag_blob.py'
$packBlobScript = Join-Path $toolsDir 'pack_blob.py'
$generatedChallengeDataPath = Join-Path (Join-Path (Split-Path -Parent $flagCheckerRoot) 'CalcHookPayload') 'GeneratedChallengeData.cs'

New-Item -ItemType Directory -Force -Path $buildDir, $objectDir | Out-Null

if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
    throw 'FlagChecker source is missing'
}

if (-not (Test-Path -LiteralPath $keyPath -PathType Leaf)) {
    throw 'FlagChecker key is missing'
}

& python $buildFlagBlobScript --key-file $keyPath --output $headerPath
if ($LASTEXITCODE -ne 0) {
    throw 'Flag blob generation failed'
}

$vcVarsPath = Resolve-VcVarsPath
$compileCommand = if ($vcVarsPath) {
    '"' + $vcVarsPath + '" >nul && '
}
else {
    ''
}

$compileCommand += 'cl /nologo /O1 /Os /GS /MD /EHsc /std:c++20 /DUNICODE /D_UNICODE'
$compileCommand += ' /I "' + $buildDir + '"'
$compileCommand += ' /Fo"' + $objectPath + '"'
$compileCommand += ' /Fe"' + $flagCheckerPath + '"'
$compileCommand += ' "' + $sourcePath + '"'
$compileCommand += ' /link /ENTRY:FlagCheckerEntry /SUBSYSTEM:WINDOWS'
$compileCommand += ' kernel32.lib user32.lib ole32.lib runtimeobject.lib'
$compileCommand += ' msvcrt.lib vcruntime.lib ucrt.lib legacy_stdio_definitions.lib'

cmd.exe /d /c $compileCommand
if ($LASTEXITCODE -ne 0) {
    throw 'FlagChecker compile failed'
}

if (-not $SkipEmbed) {
    $packArgs = @(
        $packBlobScript,
        '--input', $flagCheckerPath,
        '--output', $generatedChallengeDataPath,
        '--sequence', $Sequence
    )

    if (-not [string]::IsNullOrWhiteSpace($Locale)) {
        $packArgs += @('--locale', $Locale)
    }
    if (-not [string]::IsNullOrWhiteSpace($NumberLocale)) {
        $packArgs += @('--number-locale', $NumberLocale)
    }

    & python @packArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Stage2 embedding failed'
    }
}

Get-Item -LiteralPath $headerPath, $flagCheckerPath | Select-Object FullName, Length, LastWriteTime
