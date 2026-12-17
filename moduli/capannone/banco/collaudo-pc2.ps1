# COLLAUDO DEL CAPANNONE SUL PC2 (reparto Collaudo, 17/12/2026).
# Prepara una copia pulita del ramo distretto/capannone in una cartella a parte sull'SSD e lancia, in ordine,
# le misure del banco che servono ai cancelli «misura» dei motori. Non tocca mai i dati veri di NG.
# Si lancia solo quando lo dice Nico. Uso:
#   powershell -ExecutionPolicy Bypass -File "<copia>\moduli\capannone\banco\collaudo-pc2.ps1"
# oppure, per una prova breve: ... -Breve
param(
  [string]$Cartella = "C:\Users\nicob\Desktop\DOUNGEON MASTER\prove-collaudo\capannone",
  [string]$Ramo = "distretto/capannone",
  [switch]$Breve
)
$ErrorActionPreference = "Stop"

# 1. Copia pulita del ramo (mai la cartella di lavoro di NG).
if (-not (Test-Path "$Cartella\.git")) {
  git clone --branch $Ramo https://github.com/Bertollo27/Codex-New-Gen.git $Cartella
} else {
  git -C $Cartella fetch origin $Ramo
  git -C $Cartella checkout -B $Ramo "origin/$Ramo"
  git -C $Cartella reset --hard "origin/$Ramo"
}
Set-Location $Cartella
npm ci --no-audit --no-fund
$commit = (git rev-parse --short HEAD)

# 2. La campagna di prova va sull'SSD (decisione di Nico del 17/12: dati del mondo sul C:).
$env:TEMP = "$Cartella\tmp"; $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null

# 3. Le misure, in ordine. Ognuna esce con 1 se una sonda fallisce o un obiettivo è rosso.
$giorniMese = if ($Breve) { "3" } else { "30" }
$prove = @(
  @{ nome = "giornale da solo, 500 PNG, un mese";   arg = @("--scala","500","--giorni",$giorniMese,"--motori","giornale") },
  @{ nome = "relazioni (col paese), 500 PNG, un mese"; arg = @("--scala","500","--giorni",$giorniMese,"--motori","paese,relazioni") },
  @{ nome = "crescita, 500 PNG, un mese";           arg = @("--scala","500","--giorni",$giorniMese,"--motori","giornale,crescita") },
  @{ nome = "mercato, 500 PNG, un mese";            arg = @("--scala","500","--giorni",$giorniMese,"--motori","giornale,mercato") },
  @{ nome = "mestieri, 500 PNG, un mese";           arg = @("--scala","500","--giorni",$giorniMese,"--motori","giornale,mercato,mestieri") },
  @{ nome = "politica, 500 PNG, un mese";           arg = @("--scala","500","--giorni",$giorniMese,"--motori","giornale,politica") },
  @{ nome = "tutti insieme, 500 PNG, un mese";      arg = @("--scala","500","--giorni",$giorniMese) },
  @{ nome = "tutti insieme, 5000 PNG, un giorno";   arg = @("--scala","5000","--giorni","1") },
  @{ nome = "ripetibilità A, 50 PNG, 7 giorni";     arg = @("--scala","50","--giorni","7","--seme","ripeti") },
  @{ nome = "ripetibilità B, 50 PNG, 7 giorni";     arg = @("--scala","50","--giorni","7","--seme","ripeti") }
)

$riassunto = @()
foreach ($p in $prove) {
  Write-Host "`n=== $($p.nome) ===" -ForegroundColor Cyan
  $inizio = Get-Date
  $uscita = & npm run --silent banco -- @($p.arg) 2>&1
  $codice = $LASTEXITCODE
  $uscita | Write-Host
  $impronta = ($uscita | Select-String -Pattern "impronta (\w+)" | Select-Object -First 1).Matches.Groups[1].Value
  $righe = $uscita | Select-String -Pattern "^(VERDE|ROSSO) " | ForEach-Object { $_.Line }
  $riassunto += [pscustomobject]@{
    prova = $p.nome; esito = $(if ($codice -eq 0) { "verde" } else { "rosso" }); impronta = $impronta
    obiettivi = ($righe -join " | "); minuti = [math]::Round(((Get-Date) - $inizio).TotalMinutes, 1)
  }
}

# 4. Ripetibilità: stesso seme, stessa impronta.
$a = $riassunto | Where-Object { $_.prova -like "ripetibilità A*" }
$b = $riassunto | Where-Object { $_.prova -like "ripetibilità B*" }
$ripete = ($a.impronta -and $a.impronta -eq $b.impronta)

# 5. Resoconto in un file solo, accanto agli esiti del banco.
$file = "$Cartella\moduli\capannone\banco\esiti\collaudo-$(Get-Date -Format 'yyyy-MM-dd-HHmm').json"
[pscustomobject]@{ commit = $commit; quando = (Get-Date).ToString("s"); breve = [bool]$Breve; ripetibile = $ripete; prove = $riassunto } |
  ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 $file
Write-Host "`nResoconto: $file" -ForegroundColor Green
$riassunto | Format-Table prova, esito, minuti -AutoSize
Write-Host "Ripetibile (stesso seme, stessa impronta): $ripete"
