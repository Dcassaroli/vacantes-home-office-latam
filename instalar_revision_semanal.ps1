$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "bot_vacantes_latam.py"
$python = (Get-Command python -ErrorAction Stop).Source
if (!(Test-Path $script)) { throw "No encuentro bot_vacantes_latam.py en $PSScriptRoot" }
$taskName = "Vacantes LATAM - Revision de vigencia cada 7 dias"
$action = "`"$python`" `"$script`" --revisar-vigencia"
schtasks.exe /Create /SC DAILY /MO 7 /ST 09:00 /TN $taskName /TR $action /F | Out-Host
Write-Host "Tarea programada: revisión cada 7 días a las 09:00."
Write-Host "Para quitarla: schtasks /Delete /TN `"$taskName`" /F"
