# Controllo automatico dello schema degli script generatori (metodi/script-generatori.md).
# Uso: python3 controlla_schema.py  -> elenco dei problemi, esce con 1 se ce ne sono
import os, re, json, glob, sys
QUI = os.path.dirname(os.path.abspath(__file__)); REG = os.path.join(QUI, "..", "regole")
# file comuni (librerie e strumenti) dove i predefiniti sono ammessi
COMUNI = {"legno.py", "regole.py", "schede.py", "controlla_schema.py", "griglia.py", "varieta_sedie.py", "stanza.py", "scena.py",
          "catena.py", "disposizioni.py", "foto_scena.py", "set10.py", "muro.py", "masso.py"}
problemi = []
schede = {}
for f in glob.glob(os.path.join(REG, "schede", "*", "*.json")) + glob.glob(os.path.join(REG, "materiali", "*.json")):
    d = json.load(open(f, encoding="utf-8")); schede[d.get("id")] = (f, d)
    for k in ("id", "gruppo", "titolo", "descrizione", "fonte"):
        if k not in d: problemi.append(f"{os.path.relpath(f, REG)}: manca «{k}»")
nomi_mat = {i.split(".", 1)[1] for i in schede if i and i.startswith(("legno.", "pietra.", "metallo.", "tessuto."))}
nomi_tipi = {i.split(".", 1)[1] for i in schede if i and i.startswith("tipo.")}
nomi_liv = {i.split(".", 1)[1] for i in schede if i and i.startswith("livello.")}
for f, d in schede.values():
    for g, dd in d.get("preferenze", {}).items():
        for i in dd:
            if i not in schede: problemi.append(f"{os.path.relpath(f, REG)}: preferenza verso «{i}» che non esiste")
for f in glob.glob(os.path.join(QUI, "*.py")) + glob.glob(os.path.join(QUI, "forme", "*.py")) + glob.glob(os.path.join(QUI, "anelli", "*.py")):
    if os.path.basename(f) in COMUNI: continue
    for n, riga in enumerate(open(f, encoding="utf-8"), 1):
        codice = riga.split("#")[0]
        if re.search(r"\blin\(\(\s*0?\.\d", codice): problemi.append(f"codice/{os.path.basename(f)}:{n}: colore scritto nel codice (va nella scheda del materiale)")
        for parola in nomi_mat | nomi_liv:
            if re.search(r"[\"']" + re.escape(parola) + r"[\"']", codice): problemi.append(f"codice/{os.path.basename(f)}:{n}: «{parola}» scritto nel codice (va in una scheda)")
# la catena: ogni anello di regole/catena.json ha il suo script comune, e l'ordine rispetta i «dopo»
cat = json.load(open(os.path.join(REG, "catena.json"), encoding="utf-8")); visti = set()
for a in cat["anelli"]:
    if not os.path.exists(os.path.join(QUI, "anelli", a["id"] + ".py")): problemi.append(f"catena.json: manca codice/anelli/{a['id']}.py")
    for d_ in a.get("dopo", []):
        if d_ not in visti: problemi.append(f"catena.json: «{a['id']}» viene prima di «{d_}»")
    visti.add(a["id"])
NON_PEZZI = ("cursori.json", "stanza.json", "catena.json", "controllo.json", "lusso.json", "pannello.json")
for f in glob.glob(os.path.join(REG, "*.json")):
    if os.path.basename(f) in NON_PEZZI: continue
    d = json.load(open(f, encoding="utf-8"))
    for chiave in ("materiali", "livelli", "colori"):
        if chiave in d: problemi.append(f"regole/{os.path.basename(f)}: «{chiave}» dentro il file di un solo pezzo (va nelle schede comuni)")
    if "schede" not in d: problemi.append(f"regole/{os.path.basename(f)}: manca l'ordine delle schede («schede.ordine»)")
print("\n".join(problemi) if problemi else "schema rispettato")
sys.exit(1 if problemi else 0)
