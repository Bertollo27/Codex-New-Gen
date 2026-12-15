# Avvio di Codex New Gen dall'icona sul desktop (powershell -WindowStyle Hidden -File avvia.ps1), ripreso ripulito
# dall'avvio del Codex di prima. PRIMA aggiorna (scarica le novità del ramo seguito, prepara dipendenze e interfaccia
# solo se il codice è cambiato), POI avvia: accende il server senza finestra e mostra il programma in una finestra sua.
# Se il server è già acceso con la stessa versione apre solo la finestra. Chiudere la finestra non spegne il server.
# I dati stanno in dati\, fuori da git: l'aggiornamento non li tocca.
$ErrorActionPreference = "Continue"
Add-Type -AssemblyName PresentationFramework
function Avviso($testo) { [System.Windows.MessageBox]::Show($testo, "Codex New Gen") | Out-Null }

$radice = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path   # la cartella del programma
Set-Location $radice
$porta = 4500
$indirizzo = "http://127.0.0.1:$porta"
function Risponde { try { Invoke-WebRequest "$indirizzo/api/catalogo" -UseBasicParsing -TimeoutSec 2 | Out-Null; return $true } catch { return $false } }

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
  Avviso "Manca Node.js. Scarica la versione LTS da https://nodejs.org e poi riapri Codex New Gen."
  exit 1
}

# 1. L'aggiornamento: le novità dal ramo che il PC segue. Senza rete si parte con quello che c'è.
$env:GIT_TERMINAL_PROMPT = "0"
$ramo = (& git rev-parse --abbrev-ref HEAD 2>$null)
if ($ramo -and $ramo -ne "HEAD") {
  & git fetch origin $ramo *> $null
  if ($LASTEXITCODE -eq 0) { & git reset --hard "origin/$ramo" *> $null }
}
$firma = (& git rev-parse HEAD 2>$null) + "|" + (Get-FileHash package-lock.json).Hash
New-Item -ItemType Directory -Force (Join-Path $radice "dati") | Out-Null
$segno = Join-Path $radice "dati\.preparato"
$avviato = Join-Path $radice "dati\.avviato"   # la versione del server acceso

$stessa = (Risponde) -and (Test-Path $avviato) -and ((Get-Content $avviato -Raw).Trim() -eq $firma)
if (-not $stessa) {
  # 2. Il server acceso con la versione vecchia si chiude: col numero che ha scritto (dati\.server-pid), poi
  #    dall'elenco dei processi con un tempo massimo (su un PC Get-CimInstance non rispondeva, 09/12/2026).
  $filePid = Join-Path $radice "dati\.server-pid"
  if ((Risponde) -and (Test-Path $filePid)) {
    $p = Get-Process -Id ([int]((Get-Content $filePid -Raw).Trim())) -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -eq 'node') { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 1 }
  }
  if (Risponde) {
    $lavoro = Start-Job -ArgumentList $radice {
      param($r)
      Get-CimInstance Win32_Process -Filter "Name='node.exe'" -OperationTimeoutSec 10 |
        Where-Object { $_.CommandLine -match 'server[\\/]avvio\.ts' } | ForEach-Object { $_.ProcessId }
    }
    if (Wait-Job $lavoro -Timeout 15) { Receive-Job $lavoro | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue } }
    Remove-Job $lavoro -Force -ErrorAction SilentlyContinue
  }

  # 3. Dipendenze e interfaccia si preparano solo quando il codice è cambiato.
  $pronto = (Test-Path "client\dist\index.html") -and (Test-Path $segno) -and ((Get-Content $segno -Raw).Trim() -eq $firma)
  if (-not $pronto) {
    $p = Start-Process cmd -ArgumentList '/c', 'title Codex New Gen - preparo l''aggiornamento && npm install --no-audit --no-fund --loglevel=error && npm run build --silent' -WorkingDirectory $radice -Wait -PassThru
    if ($p.ExitCode -ne 0) {
      Avviso "La preparazione non è riuscita. Apri «Avvia Codex New Gen.bat» nella cartella del programma per vedere l'errore."
      exit 1
    }
    Set-Content $segno $firma
  }

  # 4. Il server, senza finestra (quello che dice va in dati\server.log).
  $log = Join-Path $radice "dati\server.log"
  Start-Process cmd -ArgumentList '/c', "node --no-warnings server\avvio.ts >> `"$log`" 2>&1" -WorkingDirectory $radice -WindowStyle Hidden | Out-Null
  $acceso = $false
  for ($i = 0; $i -lt 60 -and -not $acceso; $i++) { Start-Sleep -Milliseconds 500; $acceso = Risponde }
  if (-not $acceso) {
    Avviso "Codex New Gen non si è acceso. Guarda dati\server.log nella cartella del programma, oppure apri «Avvia Codex New Gen.bat»."
    exit 1
  }
  Set-Content $avviato $firma
}

# 5. Il programma in una finestra sua, senza barra del browser (Edge c'è su ogni Windows), con un profilo tutto suo.
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { Start-Process $indirizzo; exit 0 }
$profilo = Join-Path $radice "dati\edge"
Start-Process $edge -ArgumentList "--app=$indirizzo", "--user-data-dir=`"$profilo`"", "--no-first-run", "--disable-background-mode", "--autoplay-policy=no-user-gesture-required" | Out-Null
