# PREPARA IL MOTORE DEI MODELLI per il Banco della scena (una volta per PC).
# Il motore (programmi\motore-modelli, catena di regole della libreria) gira in Python 3.13 col modulo bpy di Blender
# 5.x (non serve Blender installato). Questo script:
#   1. trova Python 3.13 (py -3.13); se manca lo installa con winget (Python.Python.3.13, solo per l'utente);
#   2. crea un ambiente a parte in %LOCALAPPDATA%\NG\motore-modelli\python e ci installa bpy, numpy e scipy (~450 MB);
#   3. scrive in %APPDATA%\banco-scena\impostazioni.json dove stanno il Python e il codice del motore.
# Uso (PowerShell): powershell -ExecutionPolicy Bypass -File <repo>\programmi\banco-scena\strumenti\prepara-motore.ps1 -Repo <cartella del repository>
param([Parameter(Mandatory = $true)][string]$Repo, [string]$Dati = '')
$ErrorActionPreference = 'Stop'
$ambiente = Join-Path $env:LOCALAPPDATA 'NG\motore-modelli\python'
$py = Join-Path $ambiente 'Scripts\python.exe'

if (-not (Test-Path $py)) {
  $base = $null
  try { $base = (& py -3.13 -c "import sys; print(sys.executable)") 2>$null } catch { }
  if (-not $base) {
    Write-Host 'Python 3.13 non c''è: lo installo con winget (solo per questo utente)…'
    winget install --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
    $base = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
    if (-not (Test-Path $base)) { throw "Python 3.13 non trovato dopo l'installazione: installalo da https://www.python.org e rilancia" }
  }
  Write-Host "Creo l'ambiente del motore in $ambiente"
  New-Item -ItemType Directory -Force -Path (Split-Path $ambiente) | Out-Null
  & $base -m venv $ambiente
}
Write-Host 'Installo bpy, numpy, scipy, trimesh, Pillow, shapely, networkx e scikit-image (la prima volta ~450 MB)…'
& $py -m pip install --upgrade --disable-pip-version-check pip | Out-Null
& $py -m pip install --disable-pip-version-check 'bpy>=5.3,<6' numpy scipy trimesh pillow shapely networkx scikit-image
& $py -c "import bpy, numpy, scipy, trimesh, shapely, networkx, skimage; print('bpy', bpy.app.version_string, 'pronto')"
if ($LASTEXITCODE -ne 0) { throw 'bpy non si apre' }

$motore = Join-Path $Repo 'programmi\motore-modelli\codice'
if (-not (Test-Path (Join-Path $motore 'catena.py'))) { Write-Warning "Il codice del motore non c'è ancora in $motore (arriva col thread della libreria di regole): il banco lo dirà finché manca." }
$cartella = Join-Path $env:APPDATA 'banco-scena'
New-Item -ItemType Directory -Force -Path $cartella | Out-Null
$f = Join-Path $cartella 'impostazioni.json'
$imp = @{}
if (Test-Path $f) { (Get-Content $f -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $imp[$_.Name] = $_.Value } }
$imp['python'] = $py; $imp['motore'] = $motore
if ($Dati) { $imp['dati'] = $Dati }
$imp | ConvertTo-Json | Set-Content -Encoding UTF8 $f
Write-Host "Fatto: $f"
