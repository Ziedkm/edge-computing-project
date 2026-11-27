# Purpose: run pytest from the project root, no matter which folder PowerShell is in.
[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $PytestArgs = @()
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "Virtual environment not found: $python" -ForegroundColor Red
    exit 1
}

& $python -m pytest @PytestArgs
exit $LASTEXITCODE
