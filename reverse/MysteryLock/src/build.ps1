param(
    [string]$Configuration = 'Release',
    [string]$RuntimeIdentifier = 'win-x64',
    [string]$Stage2Sequence = '118,93,135,130,135,84,92,94,110,118,111,82,136,110,118,93',
    [string]$Stage2Locale,
    [string]$Stage2NumberLocale
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$flagCheckerBuildScript = Join-Path $root 'FlagChecker\build.ps1'
$buildIlScript = Join-Path $root 'build-il.ps1'
$buildAotScript = Join-Path $root 'build-aot.ps1'

& $flagCheckerBuildScript -Configuration $Configuration -Sequence $Stage2Sequence -Locale $Stage2Locale -NumberLocale $Stage2NumberLocale
& $buildIlScript -Configuration $Configuration
& $buildAotScript -Configuration $Configuration -RuntimeIdentifier $RuntimeIdentifier
