# Mette sul desktop l'icona «Codex New Gen» (il sigillo NG), che prima aggiorna e poi avvia il programma.
# Si lancia una volta sola; rilanciarla rifà l'icona (per esempio dopo aver cambiato il logo).
$avvia = Join-Path $PSScriptRoot "avvia.ps1"
$desktop = [Environment]::GetFolderPath("Desktop")
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop "Codex New Gen.lnk"))
$s.TargetPath = "powershell.exe"
$s.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$avvia`""
$s.WorkingDirectory = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$s.IconLocation = Join-Path $PSScriptRoot "ng.ico"
$s.Description = "Aggiorna e avvia Codex New Gen"
$s.Save()
Write-Output "Icona creata: $(Join-Path $desktop 'Codex New Gen.lnk')"
