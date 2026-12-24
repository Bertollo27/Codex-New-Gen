#!/bin/bash
# Genera N angoli diversi dallo stesso script: bash angoli.sh 1 2 3 4 5 6   (CURSORI opzionale)
QUI="$(cd "$(dirname "$0")" && pwd)"; USC="$QUI/../uscite"
for s in "$@"; do PX=${PX:-1200} CAMPIONI=${CAMPIONI:-64} python3 "$QUI/stanza.py" "$s" "$USC/angolo-$s" > "$USC/angolo-$s.log" 2>&1 && echo "angolo $s ok" || echo "angolo $s ERRORE"; done
