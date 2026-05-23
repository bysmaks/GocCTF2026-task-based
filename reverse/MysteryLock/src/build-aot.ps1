param(
    [string]$Configuration = "Release",
    [string]$RuntimeIdentifier = "win-x64"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$msbuild = "C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe"
$minhookProject = Join-Path $root "CalcHookPayload.Native\minhook\build\libMinHook.vcxproj"
$payloadNativeProject = Join-Path $root "CalcHookPayload.Native\CalcHookPayloadNative.vcxproj"
$payloadProject = Join-Path $root "CalcHookPayload\CalcHookPayload.csproj"
$hostProject = Join-Path $root "CalcHookHost\CalcHookHost.csproj"
$postIlScript = Join-Path $root "run-post-il.ps1"

$inputDir = Join-Path $root "dist\artifacts\il\input\$Configuration"
$preparedDir = Join-Path $root "dist\artifacts\il\prepared\$Configuration"
$payloadPublishDir = Join-Path $root "CalcHookPayload\bin\$Configuration\net9.0\$RuntimeIdentifier\publish"
$hostPublishDir = Join-Path $root "CalcHookHost\bin\$Configuration\net9.0\$RuntimeIdentifier\publish"
$shipDir = Join-Path $root "dist\$Configuration\$RuntimeIdentifier"

$renamedHostPath = Join-Path $hostPublishDir "MysteryLock.exe"
$renamedPayloadPath = Join-Path $hostPublishDir "MysteryLock.dll"
$shipHostPath = Join-Path $shipDir "MysteryLock.exe"
$shipPayloadPath = Join-Path $shipDir "MysteryLock.dll"
$hostManagedPath = Join-Path $inputDir "HMysteryLock.Managed.dll"
$payloadManagedPath = Join-Path $inputDir "PMysteryLock.Managed.dll"
$preparedHostManagedPath = Join-Path $preparedDir "HMysteryLock.Managed.dll"
$preparedPayloadManagedPath = Join-Path $preparedDir "PMysteryLock.Managed.dll"

function Wait-ForFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [int]$Attempts = 20,
        [int]$DelayMilliseconds = 100
    )

    for ($attempt = 0; $attempt -lt $Attempts; $attempt++) {
        if (Test-Path $Path) {
            return $true
        }

        Start-Sleep -Milliseconds $DelayMilliseconds
    }

    return $false
}

if ((-not (Wait-ForFile -Path $hostManagedPath)) -or (-not (Wait-ForFile -Path $payloadManagedPath))) {
    throw "Managed IL artifacts were not found in $inputDir. Run build-il.ps1 first."
}

Write-Host "[build-aot] running post-IL step"
& $postIlScript -InputDir $inputDir -OutputDir $preparedDir

if ((-not (Wait-ForFile -Path $preparedHostManagedPath)) -or (-not (Wait-ForFile -Path $preparedPayloadManagedPath))) {
    throw "Prepared assemblies were not found in $preparedDir after the post-IL step."
}

Write-Host "[build-aot] MinHook"
& $msbuild $minhookProject /p:Configuration=$Configuration /p:Platform=x64 | Out-Host

Write-Host "[build-aot] CalcHookPayloadNative"
& $msbuild $payloadNativeProject /t:Rebuild /p:Configuration=$Configuration /p:Platform=x64 | Out-Host

Write-Host "[build-aot] PMysteryLock"
dotnet publish $payloadProject -c $Configuration -r $RuntimeIdentifier -p:PreparedAssemblyDir=$preparedDir
if ($LASTEXITCODE -ne 0) {
    throw "PMysteryLock publish failed"
}

Write-Host "[build-aot] HMysteryLock"
dotnet publish $hostProject -c $Configuration -r $RuntimeIdentifier -p:PreparedAssemblyDir=$preparedDir
if ($LASTEXITCODE -ne 0) {
    throw "HMysteryLock publish failed"
}

Write-Host "[build-aot] staging renamed artifacts"
Copy-Item (Join-Path $payloadPublishDir "PMysteryLock.dll") $renamedPayloadPath -Force
Copy-Item (Join-Path $hostPublishDir "HMysteryLock.exe") $renamedHostPath -Force

Write-Host "[build-aot] creating ship folder"
New-Item -ItemType Directory -Force -Path $shipDir | Out-Null
Get-ChildItem $shipDir -Force -ErrorAction SilentlyContinue | Remove-Item -Force -Recurse
Copy-Item $renamedHostPath $shipHostPath -Force
Copy-Item $renamedPayloadPath $shipPayloadPath -Force

Write-Host "[build-aot] ship folder ready: $shipDir"
