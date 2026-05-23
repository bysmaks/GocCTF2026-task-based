param(
    [string]$Configuration = "Release"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$hostManagedProject = Join-Path $root "CalcHookHost\CalcHookHost.Managed.csproj"
$payloadManagedProject = Join-Path $root "CalcHookPayload\CalcHookPayload.Managed.csproj"
$inputDir = Join-Path $root "dist\artifacts\il\input\$Configuration"
$preparedDir = Join-Path $root "dist\artifacts\il\prepared\$Configuration"
$postIlScript = Join-Path $root "run-post-il.ps1"

Write-Host "[build-il] preparing IL artifact directories"
New-Item -ItemType Directory -Force -Path $inputDir | Out-Null
Get-ChildItem $inputDir -Force -ErrorAction SilentlyContinue | Remove-Item -Force -Recurse

Write-Host "[build-il] HMysteryLock.Managed"
dotnet build $hostManagedProject -c $Configuration -o $inputDir
if ($LASTEXITCODE -ne 0) {
    throw "HMysteryLock.Managed build failed"
}

Write-Host "[build-il] PMysteryLock.Managed"
dotnet build $payloadManagedProject -c $Configuration -o $inputDir
if ($LASTEXITCODE -ne 0) {
    throw "PMysteryLock.Managed build failed"
}

Write-Host "[build-il] running post-IL step"
& $postIlScript -InputDir $inputDir -OutputDir $preparedDir

Write-Host "[build-il] IL artifacts ready: $inputDir"
Write-Host "[build-il] Prepared IL artifacts ready: $preparedDir"
