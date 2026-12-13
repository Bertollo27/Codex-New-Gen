@echo off
rem Avvia Codex New Gen: aggiorna dal repository, ricostruisce l'interfaccia e apre il programma.
cd /d "%~dp0"
git pull --ff-only
call npm install --no-audit --no-fund
call npm run build
start "" http://127.0.0.1:4500
node --no-warnings server/avvio.ts
