param(
    [Parameter(Mandatory = $true)]
    [string]$InputDir,

    [Parameter(Mandatory = $true)]
    [string]$OutputDir,

    [string]$ReactorExe = $env:DOTNET_REACTOR_EXE
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($ReactorExe)) {
    $ReactorExe = "C:\Program Files (x86)\Eziriz\.NET Reactor\dotNET_Reactor.Console.exe"
}

if (-not (Test-Path $ReactorExe)) {
    throw ".NET Reactor console was not found at '$ReactorExe'. Set DOTNET_REACTOR_EXE if it is installed elsewhere."
}

$protectedAssemblies = @(
    "HMysteryLock.Managed.dll",
    "PMysteryLock.Managed.dll"
)

function Invoke-ReactorProtection {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SourcePath,

        [Parameter(Mandatory = $true)]
        [string]$TargetPath
    )

    $arguments = @(
        "-licensed",
        "-nodialog",
        "-file", $SourcePath,
        "-targetfile", $TargetPath,
        "-embed", "0",
        "-merge", "0",
        "-compression", "0",
        "-antitamp", "0",
        "-suppressildasm", "0",
        "-control_flow_obfuscation", "0",
        "-declarative_protection", "0",
        "-stringencryption", "1",
        "-hide_calls", "0",
        "-nativeexe", "0",
        "-necrobit", "0",
        "-necrobit_comp", "0",
        "-internalization", "0",
        "-resourceencryption", "0",
        "-resourcecompression", "nocompression",
        "-obfuscation", "1",
        "-obfuscate_public_types", "0",
        "-mapping_file", "0",
        "-incremental_obfuscation", "0",
        "-exclude_enums", "0",
        "-exclude_events", "0",
        "-exclude_fields", "0",
        "-exclude_methods", "0",
        "-exclude_properties", "0",
        "-exclude_types", "0",
        "-exclude_serializable_types", "0",
        "-unprintable_characters", "0"
    )

    & $ReactorExe @arguments

    if ($LASTEXITCODE -ne 0) {
        throw ".NET Reactor failed for '$SourcePath' with exit code $LASTEXITCODE."
    }
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
Get-ChildItem $OutputDir -Force -ErrorAction SilentlyContinue | Remove-Item -Force -Recurse

foreach ($assemblyName in $protectedAssemblies) {
    $sourcePath = Join-Path $InputDir $assemblyName
    $targetPath = Join-Path $OutputDir $assemblyName

    if (-not (Test-Path $sourcePath)) {
        throw "Required IL assembly '$sourcePath' was not found."
    }

    Write-Host "[post-il] protecting $assemblyName with .NET Reactor (renamer + string encryption only)"
    Invoke-ReactorProtection -SourcePath $sourcePath -TargetPath $targetPath
}

Get-ChildItem $InputDir -File | Where-Object {
    ($protectedAssemblies -notcontains $_.Name) -and
    (-not (Test-Path (Join-Path $OutputDir $_.Name)))
} | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $OutputDir $_.Name) -Force
}

foreach ($assemblyName in $protectedAssemblies) {
    $targetPath = Join-Path $OutputDir $assemblyName

    if (-not (Test-Path $targetPath)) {
        throw "Prepared assembly '$targetPath' was not produced."
    }
}

Write-Host "[post-il] prepared IL artifacts in $OutputDir"
