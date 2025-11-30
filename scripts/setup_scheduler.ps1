# Requires: Windows Task Scheduler privileges
# This script registers daily tasks to run analysis scripts using the local venv Python.

param(
    [string]$TimeStats = "06:00",
    [string]$TimeOffers = "06:30",
    [string]$TimeIPC = "07:00"
)

$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "No se encontró venv Python en: $venvPython. Usando 'python' del sistema." -ForegroundColor Yellow
    $venvPython = "python"
}

function Register-DailyTask($taskName, $scriptRelPath, $time) {
    $scriptPath = Join-Path $projectRoot $scriptRelPath
    if (-not (Test-Path $scriptPath)) {
        Write-Error "No se encuentra $scriptPath"
        return
    }

    $action = New-ScheduledTaskAction -Execute $venvPython -Argument "`"$scriptPath`"" -WorkingDirectory $projectRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At ([DateTime]::Parse($time))
    $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive

    try {
        Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Force | Out-Null
        Write-Host "Tarea registrada: $taskName a las $time" -ForegroundColor Green
    } catch {
        Write-Error "Error registrando $taskName: $_"
    }
}

# Registrar tareas
Register-DailyTask -taskName "CR_Analisis_Estadisticas" -scriptRelPath "comprarata-mlops\scripts_analisis\analisis_estadisticas.py" -time $TimeStats
Register-DailyTask -taskName "CR_Deteccion_Ofertas" -scriptRelPath "comprarata-mlops\scripts_analisis\deteccion_ofertas.py" -time $TimeOffers
Register-DailyTask -taskName "CR_Comparacion_IPC" -scriptRelPath "comprarata-mlops\scripts_analisis\comparacion_ipc.py" -time $TimeIPC

Write-Host "Listo. Verifica en Task Scheduler las nuevas tareas." -ForegroundColor Cyan
