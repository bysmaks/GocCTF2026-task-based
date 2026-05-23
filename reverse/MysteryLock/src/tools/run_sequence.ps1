param(
    [Parameter(Mandatory = $true)]
    [string]$Sequence,

    [string]$MysteryLockPath,

    [int]$LaunchTimeoutSeconds = 20,

    [int]$StepDelayMilliseconds = 250,

    [int]$ButtonTimeoutMilliseconds = 5000,

    [int]$HostExitTimeoutMilliseconds = 15000,

    [int]$WaitForPathTimeoutSeconds = 10,

    [string]$WaitForPath,

    [switch]$KeepExistingCalculator,

    [switch]$NoEquals
)

$ErrorActionPreference = "Stop"

$commandToAutomationId = @{
    80 = "negateButton"
    81 = "clearButton"
    82 = "clearEntryButton"
    83 = "backSpaceButton"
    84 = "decimalSeparatorButton"
    91 = "divideButton"
    92 = "multiplyButton"
    93 = "plusButton"
    94 = "minusButton"
    110 = "squareRootButton"
    111 = "xpower2Button"
    114 = "invertButton"
    118 = "percentButton"
    121 = "equalButton"
    130 = "num0Button"
    131 = "num1Button"
    132 = "num2Button"
    133 = "num3Button"
    134 = "num4Button"
    135 = "num5Button"
    136 = "num6Button"
    137 = "num7Button"
    138 = "num8Button"
    139 = "num9Button"
}

function Resolve-MysteryLockPath {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $resolved = Resolve-Path -LiteralPath $Path -ErrorAction SilentlyContinue
    if ($resolved) {
        return $resolved.Path
    }

    throw "MysteryLock executable was not found: $Path"
}

function Parse-Sequence {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Text,

        [switch]$NoEquals
    )

    $parsed = @()
    foreach ($part in ($Text -split ",")) {
        $trimmed = $part.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed)) {
            continue
        }

        $commandId = 0
        if (-not [int]::TryParse($trimmed, [ref]$commandId)) {
            throw "Sequence contains a non-integer token: '$trimmed'"
        }

        if (-not $commandToAutomationId.ContainsKey($commandId)) {
            throw "Sequence contains an unsupported command id: $commandId"
        }

        $parsed += $commandId
    }

    if ($parsed.Count -eq 0) {
        throw "Sequence did not contain any command ids"
    }

    if (-not $NoEquals -and $parsed[-1] -ne 121) {
        $parsed += 121
    }

    return ,$parsed
}

function Stop-ExistingCalculator {
    Get-Process CalculatorApp, Calculator -ErrorAction SilentlyContinue | Stop-Process -Force
}

function Wait-ForCalculatorProcess {
    param(
        [Parameter(Mandatory = $true)]
        [datetime]$Deadline
    )

    while ((Get-Date) -lt $Deadline) {
        $calculatorProcess = Get-Process CalculatorApp -ErrorAction SilentlyContinue |
            Sort-Object StartTime -Descending |
            Select-Object -First 1

        if ($calculatorProcess) {
            return $calculatorProcess
        }

        Start-Sleep -Milliseconds 250
    }

    throw "CalculatorApp.exe did not appear within the timeout"
}

function Wait-ForCalculatorWindow {
    param(
        [Parameter(Mandatory = $true)]
        [System.Diagnostics.Process]$CalculatorProcess,

        [Parameter(Mandatory = $true)]
        [datetime]$Deadline
    )

    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $windowCondition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ProcessIdProperty,
        $CalculatorProcess.Id)

    while ((Get-Date) -lt $Deadline) {
        $window = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $windowCondition)
        if (-not $window) {
            $window = $root.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $windowCondition)
        }

        if ($window) {
            return $window
        }

        Start-Sleep -Milliseconds 250
    }

    throw "Calculator window for pid $($CalculatorProcess.Id) was not found within the timeout"
}

function Find-Button {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Parent,

        [Parameter(Mandatory = $true)]
        [string]$AutomationId,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutMilliseconds
    )

    $condition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::AutomationIdProperty,
        $AutomationId)

    $deadline = (Get-Date).AddMilliseconds($TimeoutMilliseconds)
    while ((Get-Date) -lt $deadline) {
        $element = $Parent.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $condition)
        if ($element) {
            return $element
        }

        Start-Sleep -Milliseconds 100
    }

    throw "Calculator button '$AutomationId' was not found within the timeout"
}

function Invoke-Button {
    param(
        [Parameter(Mandatory = $true)]
        [System.Windows.Automation.AutomationElement]$Element,

        [Parameter(Mandatory = $true)]
        [string]$AutomationId,

        [Parameter(Mandatory = $true)]
        [int]$CommandId,

        [Parameter(Mandatory = $true)]
        [int]$StepNumber
    )

    if (-not $Element.Current.IsEnabled) {
        throw "Step $StepNumber command $CommandId button '$AutomationId' is disabled"
    }

    $invokePattern = [System.Windows.Automation.InvokePattern]$Element.GetCurrentPattern(
        [System.Windows.Automation.InvokePattern]::Pattern)

    $invokePattern.Invoke()
}

function Wait-ForPathIfRequested {
    param(
        [string]$Path,

        [int]$TimeoutSeconds
    )

    if ([string]::IsNullOrWhiteSpace($Path)) {
        return
    }

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $Path) {
            Write-Host "[run-sequence] path appeared: $Path"
            return
        }

        Start-Sleep -Milliseconds 200
    }

    throw "Expected path did not appear within the timeout: $Path"
}

if ([string]::IsNullOrWhiteSpace($MysteryLockPath)) {
    $MysteryLockPath = Join-Path $PSScriptRoot "..\dist\Release\win-x64\MysteryLock.exe"
}

$resolvedMysteryLockPath = Resolve-MysteryLockPath -Path $MysteryLockPath
$commands = Parse-Sequence -Text $Sequence -NoEquals:$NoEquals

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

if (-not $KeepExistingCalculator) {
    Write-Host "[run-sequence] stopping existing Calculator processes"
    Stop-ExistingCalculator
    Start-Sleep -Seconds 1
}

Write-Host "[run-sequence] launching $resolvedMysteryLockPath"
$launcherProcess = Start-Process -FilePath $resolvedMysteryLockPath -PassThru
if (-not $launcherProcess.WaitForExit($HostExitTimeoutMilliseconds)) {
    throw "MysteryLock.exe did not exit within $HostExitTimeoutMilliseconds ms"
}

if ($launcherProcess.ExitCode -ne 0) {
    throw "MysteryLock.exe exited with code $($launcherProcess.ExitCode)"
}

$launchDeadline = (Get-Date).AddSeconds($LaunchTimeoutSeconds)
$calculatorProcess = Wait-ForCalculatorProcess -Deadline $launchDeadline
$window = Wait-ForCalculatorWindow -CalculatorProcess $calculatorProcess -Deadline $launchDeadline

Write-Host "[run-sequence] calculator pid=$($calculatorProcess.Id)"
Write-Host "[run-sequence] calculator window=$($window.Current.Name)"

for ($index = 0; $index -lt $commands.Count; $index++) {
    $commandId = $commands[$index]
    $automationId = $commandToAutomationId[$commandId]
    $button = Find-Button -Parent $window -AutomationId $automationId -TimeoutMilliseconds $ButtonTimeoutMilliseconds

    Invoke-Button -Element $button -AutomationId $automationId -CommandId $commandId -StepNumber ($index + 1)
    Write-Host ("[run-sequence] step={0} command={1} button={2}" -f ($index + 1), $commandId, $automationId)

    if ($StepDelayMilliseconds -gt 0) {
        Start-Sleep -Milliseconds $StepDelayMilliseconds
    }
}

Wait-ForPathIfRequested -Path $WaitForPath -TimeoutSeconds $WaitForPathTimeoutSeconds
