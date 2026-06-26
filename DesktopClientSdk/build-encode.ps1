# PowerShell wrapper script for build-encode.bat
# This ensures the batch file runs in cmd.exe, not PowerShell

$batFile = Join-Path $PSScriptRoot "build-encode.bat"

if (-not (Test-Path $batFile)) {
    Write-Host "ERROR: build-encode.bat not found!" -ForegroundColor Red
    exit 1
}

# Execute the batch file in cmd.exe with all arguments
$arguments = @("/c", "`"$batFile`"") + $args
$process = Start-Process -FilePath "cmd.exe" -ArgumentList $arguments -Wait -NoNewWindow -PassThru

# Exit with the same code as the batch file
exit $process.ExitCode

