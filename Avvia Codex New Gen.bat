@echo off
rem Avvia Codex New Gen: aggiorna dal repository, ricostruisce l'interfaccia e apre il programma.
cd /d "%~dp0"
git pull --ff-only
call npm install --no-audit --no-fund
call npm run build
rem il modulo Mondo 3D ha il suo server, sulla porta 4510 (moduli/mondo-3d/LEGGIMI.md)
start "Mondo 3D" /min node --no-warnings moduli/mondo-3d/server/avvio.ts
rem il modulo Suono (musica dal vivo) ha il suo server, sulla porta 4520 (moduli/suono/LEGGIMI.md)
start "Suono" /min node --no-warnings moduli/suono/server/avvio.ts
start "" http://127.0.0.1:4500
node --no-warnings server/avvio.ts
