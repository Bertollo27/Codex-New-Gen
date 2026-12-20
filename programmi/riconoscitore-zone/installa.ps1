# Installa o aggiorna il riconoscitore di zone (programma residente del Banco di Dissezione).
# Si lancia sempre lo stesso: la prima volta prepara tutto, le volte dopo rifà solo quello che è cambiato.
#   - ambiente Python (venv) con PyTorch per la scheda video: solo se manca o se requisiti.txt è cambiato
#   - modelli OWLv2 e SAM: solo se mancano
#   - codice del programma: sempre (copiato in <Radice>\programma, il resto della cartella non si tocca)
#   - impostazioni.json: solo se manca (le modifiche del master restano)
#   - attività «NG Riconoscitore zone» all'accesso a Windows, poi riavvio del programma e verifica
param(
  [string]$Radice = 'D:\NG-3D\programmi\riconoscitore-zone',
  [string[]]$Cartelle = @(),
  [string]$IndiceTorch = 'https://download.pytorch.org/whl/cu126',
  [switch]$SenzaAttivita
)
$ErrorActionPreference = 'Stop'
$Qui = Split-Path -Parent $MyInvocation.MyCommand.Path
$Py = Join-Path $Radice 'venv\Scripts\python.exe'
$Pyw = Join-Path $Radice 'venv\Scripts\pythonw.exe'
$Attivita = 'NG Riconoscitore zone'
function Passo($t) { Write-Host "`n== $t" -ForegroundColor Cyan }

New-Item -ItemType Directory -Force -Path $Radice, (Join-Path $Radice 'modelli'), (Join-Path $Radice 'registro') | Out-Null

# 1. Ambiente Python
Passo 'Ambiente Python'
$Req = Join-Path $Qui 'requisiti.txt'
$ImprontaReq = (Get-FileHash $Req -Algorithm SHA256).Hash
$FileImpronta = Join-Path $Radice 'venv\requisiti.sha256'
if (-not (Test-Path $Py)) {
  $Base = $null
  foreach ($v in '3.12', '3.11', '3.10') { try { $Base = (& py "-$v" -c 'import sys; print(sys.executable)' 2>$null); if ($Base) { break } } catch { } }
  if (-not $Base) { throw 'Serve Python 3.10, 3.11 o 3.12 di sistema (winget install -e --id Python.Python.3.11).' }
  Write-Host "creo l'ambiente con $Base"
  & $Base -m venv (Join-Path $Radice 'venv')
}
if (-not (Test-Path $FileImpronta) -or (Get-Content $FileImpronta) -ne $ImprontaReq) {
  & $Py -c 'import torch' 2>$null
  if ($LASTEXITCODE -ne 0) { & $Py -m pip install torch torchvision --index-url $IndiceTorch; if ($LASTEXITCODE) { throw 'PyTorch non installato' } }
  & $Py -m pip install -r $Req; if ($LASTEXITCODE) { throw 'requisiti non installati' }
  Set-Content -Path $FileImpronta -Value $ImprontaReq
} else { Write-Host 'già a posto' }

# 2. Modelli (una volta sola, poi il programma lavora senza rete)
Passo 'Modelli OWLv2 e SAM'
$env:HF_HOME = Join-Path $Radice 'modelli'
& $Py -c "from transformers import Owlv2Processor, Owlv2ForObjectDetection, SamModel, SamProcessor; [c.from_pretrained('google/owlv2-base-patch16-ensemble') for c in (Owlv2Processor, Owlv2ForObjectDetection)]; [c.from_pretrained('facebook/sam-vit-base') for c in (SamProcessor, SamModel)]; print('modelli pronti')"
if ($LASTEXITCODE) { throw 'modelli non scaricati' }
Remove-Item Env:HF_HOME

# 3. Ferma il programma acceso, poi copia il codice nuovo
Passo 'Codice del programma'
if (Get-ScheduledTask -TaskName $Attivita -ErrorAction SilentlyContinue) { Stop-ScheduledTask -TaskName $Attivita }
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object { $_.CommandLine -like '*riconoscitore servizio*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
$Prog = Join-Path $Radice 'programma'
# il codice nuovo si prepara accanto e prende il posto del vecchio solo alla fine: se qualcosa va storto resta il vecchio
$Nuovo = Join-Path $Radice 'programma-nuovo'
if (Test-Path $Nuovo) { Remove-Item -Recurse -Force $Nuovo }
New-Item -ItemType Directory -Force -Path $Nuovo | Out-Null
Copy-Item -Recurse (Join-Path $Qui 'riconoscitore') $Nuovo
Get-ChildItem $Nuovo -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
# Windows può tenere aperti per qualche secondo i file del programma appena spento: si riprova
for ($i = 1; $i -le 10; $i++) {
  try { if (Test-Path $Prog) { Remove-Item -Recurse -Force $Prog -ErrorAction Stop }; Rename-Item $Nuovo 'programma' -ErrorAction Stop; break }
  catch { if ($i -eq 10) { throw "non riesco a sostituire $Prog : $_" }; Start-Sleep -Seconds 2 }
}
Copy-Item (Join-Path $Qui 'modulo.json'), (Join-Path $Qui 'LEGGIMI.md'), $Req $Radice -Force
& $Py -c "import sys; sys.path.insert(0, r'$Prog'); import riconoscitore as r; print(r.CODICE, r.VERSIONE)" | Tee-Object -Variable Ver | Out-Null
Write-Host "versione $Ver"

# 4. Impostazioni del master (mai sovrascritte)
$Imp = Join-Path $Radice 'impostazioni.json'
if (-not (Test-Path $Imp)) {
  Passo 'Impostazioni'
  $j = [ordered]@{ spiegazione = 'Voci che cambiano i valori di base (programma\riconoscitore\impostazioni-base.json). Gli aggiornamenti non toccano questo file.'; cartelle = @($Cartelle) }
  [IO.File]::WriteAllText($Imp, ($j | ConvertTo-Json -Depth 3), (New-Object Text.UTF8Encoding $false))
  Write-Host "creato $Imp"
}

# 5. Attività all'accesso: programma residente nascosto (pythonw, nessuna finestra)
if (-not $SenzaAttivita) {
  Passo 'Programma residente'
  $Azione = New-ScheduledTaskAction -Execute $Pyw -Argument '-m riconoscitore servizio' -WorkingDirectory $Prog
  $Quando = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
  $Regole = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
  Register-ScheduledTask -TaskName $Attivita -Action $Azione -Trigger $Quando -Settings $Regole -Description 'Riconoscitore di zone dei modelli 3D per il Banco di NG' -Force | Out-Null
  Start-ScheduledTask -TaskName $Attivita
  Start-Sleep -Seconds 4
  try { $s = Invoke-RestMethod 'http://127.0.0.1:4520/stato' -TimeoutSec 5; Write-Host "acceso: $($s.codice) $($s.versione), pausa: $($s.pausa)" } catch { Write-Host "non risponde ancora: guarda $Radice\registro\riconoscitore.log" -ForegroundColor Yellow }
}

# 6. Verifica (scheda video, modelli, prova veloce)
Passo 'Verifica'
Push-Location $Prog
$env:HF_HUB_OFFLINE = '1'
& $Py -m riconoscitore verifica
Pop-Location
