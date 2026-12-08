# Open de VD-issuetracker met werkende knoppen "Data verversen" en "Instellingen".
# Gebruik: .\serve.ps1   (of rechtsklik > Run with PowerShell). Laat het venster open; Ctrl+C stopt.
# Het bronpad (ENG-PRO Data feedback-werkmap) staat in config/tracker.toml [sources] feedback en is te wijzigen
# onder Instellingen op de pagina (data/settings.json) of in config/local.toml.
# Echte data blijft lokaal: data\ en dist\ staan niet in git.

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$py = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
& $py -m pipeline.serve @args
