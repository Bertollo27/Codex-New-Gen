"""Ricompone regole/materiali/tinte-contenuti_e_segni.json dai pezzi in regole/materiali/tinte/.

Più thread lavorano insieme sui pezzi: nessuno scrive più a mano il file comune delle tinte,
che si perderebbe le aggiunte fatte nello stesso momento da un altro. Ognuno scrive le sue
tinte in regole/materiali/tinte/<pezzo>.json ({"colori": {...}, "fonte": "..."}) e poi lancia
    python3 codice/unisci_tinte.py
Il file comune si riscrive intero da _base.json + tutti i pezzi, in un colpo solo (file
temporaneo e rinomina), quindi due lanci vicini danno lo stesso risultato.
Una tinta con lo stesso nome e colori diversi in due pezzi ferma tutto: va rinominata.
"""
import glob, json, os, sys

QUI = os.path.dirname(os.path.abspath(__file__))
CART = os.path.join(QUI, "..", "regole", "materiali", "tinte")
USCITA = os.path.join(QUI, "..", "regole", "materiali", "tinte-contenuti_e_segni.json")


def unisci():
    base = json.load(open(os.path.join(CART, "_base.json"), encoding="utf-8"))
    colori, origine, conflitti, fonti = dict(base["colori"]), {k: "_base" for k in base["colori"]}, [], [base.get("fonte", "")]
    for f in sorted(glob.glob(os.path.join(CART, "*.json"))):
        nome = os.path.splitext(os.path.basename(f))[0]
        if nome == "_base": continue
        pezzo = json.load(open(f, encoding="utf-8"))
        for k, v in pezzo.get("colori", {}).items():
            if k in colori and colori[k] != v:
                conflitti.append(f"{k}: {origine[k]} {colori[k]} contro {nome} {v}")
            elif k not in colori:
                colori[k], origine[k] = v, nome
        if pezzo.get("fonte"): fonti.append(f"{nome}: {pezzo['fonte']}")
    if conflitti:
        sys.exit("CONFLITTO DI TINTE (rinominare una delle due):\n  " + "\n  ".join(conflitti))
    out = dict(base, colori=colori, fonte=" · ".join(x for x in fonti if x))
    tmp = USCITA + f".tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh: json.dump(out, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, USCITA)
    return len(colori)


if __name__ == "__main__":
    print("tinte:", unisci())
