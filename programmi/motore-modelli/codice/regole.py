# Lettore comune delle regole (libreria di regole dei modelli, 24/12).
# Un pezzo chiede le sue misure, scelte e segni a questo modulo: i numeri stanno nei file regole/*.json,
# mai nel codice (architettura aperta, Nico 21/12). Stesso seme -> stesso risultato; seme nuovo -> pezzo nuovo.
#   r = Regole("sedia", seme=7, cursori={"usura": 1.0})
#   r.misura("alta")            -> numero nel campo del reale (triangolare min/moda/max)
#   r.scelta("stecche")         -> una delle opzioni coi suoi pesi
#   r.segno("gamba_corta")      -> None se il segno non c'è, altrimenti l'intensità (già moltiplicata dal cursore)
#   r.conta("tagli_coltello")   -> quanti (0..max, cresce col cursore)
#   r.caso("nome")              -> generatore casuale proprio di quel nome (indipendente dall'ordine delle chiamate)
import json, os, zlib
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
CARTELLA_REGOLE = os.path.join(QUI, "..", "regole")
# dati degli studi sul reale: variabile RICERCA, poi la cartella condivisa del progetto, poi la copia dentro il motore (dati-studi/)
RICERCA = os.environ.get("RICERCA") or next((p for p in ("/mnt/project-files/ricerca-reale", os.path.join(QUI, "..", "dati-studi")) if os.path.isdir(p)), "")

def _carica(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, nome + ".json"), encoding="utf-8"))

CURSORI = _carica("cursori")["cursori"]

def leggi_cursori(testo=None):
    """Cursori dalla variabile d'ambiente CURSORI (json) o dal testo; mancanti = predefinito."""
    dati = json.loads(testo or os.environ.get("CURSORI", "{}") or "{}")
    out = {}
    for k, c in CURSORI.items():
        v = float(dati.get(k, c["predefinito"])); out[k] = min(max(v, c["campo"][0]), c["campo"][1])
    return out

class Regole:
    def __init__(self, pezzo, seme, cursori=None):
        self.pezzo = pezzo; self.seme = int(seme); self.dati = _carica(pezzo)
        self.cursori = cursori if cursori is not None else leggi_cursori()
        self.registro = {"pezzo": pezzo, "seme": self.seme, "cursori": self.cursori, "misure": {}, "scelte": {}, "segni": {}}

    def caso(self, nome):
        return np.random.default_rng([self.seme, zlib.crc32((self.pezzo + ":" + nome).encode())])

    def misura(self, nome):
        m = self.dati["misure"][nome]
        if "regola" in m: lo, mo, hi = self._da_studio(m)
        else: (lo, hi), mo = m["campo"], m.get("moda", sum(m["campo"]) / 2)
        rr = self.caso("misura:" + nome)       # estratto sempre, così le altre misure non si spostano
        if hi - lo < 1e-9: rr.random(); v = float(lo)                 # campo chiuso (es. uno studio con un solo esemplare)
        else: v = float(rr.triangular(lo, min(max(mo, lo), hi), hi))
        self.registro["misure"][nome] = round(v, 4); return v

    def campo(self, nome, chiave="disposizione"):
        m = self.dati[chiave][nome]; (lo, hi), mo = m["campo"], m.get("moda", sum(m["campo"]) / 2)
        v = float(self.caso(chiave + ":" + nome).triangular(lo, mo, hi)); self.registro["misure"][nome] = round(v, 4); return v

    def _da_studio(self, m):
        """Legge media/min/max da un file di regole degli studi sul reale (formato regole-analisi/1)."""
        f = os.path.join(RICERCA, "ambienti/E2231-muro/dati/regole-E2231.json")
        for r in json.load(open(f, encoding="utf-8"))["regole"]:
            if r["id"] != m["regola"]: continue
            for v in r.get("varianti", []):
                if v["quando"] == m["quando"]: return v["min"], v["media"], v["max"]
        raise KeyError(m["regola"])

    def scelta(self, nome, chiave="struttura"):
        s = self.dati[chiave][nome]; p = np.array(s["pesi"], float)
        i = int(self.caso("scelta:" + nome).choice(len(p), p=p / p.sum()))
        v = s["opzioni"][i]; self.registro["scelte"][nome] = v; return v

    def _forza(self, s): return self.cursori.get(s.get("cursore", ""), 1.0)

    def segno(self, nome):
        s = self.dati["segni"][nome]; k = self._forza(s); r = self.caso("segno:" + nome)
        p = min(1.0, s.get("probabilita", 1.0) * k)
        if k <= 0 or r.random() >= p: self.registro["segni"][nome] = None; return None
        lo, hi = s.get("intensita", [1.0, 1.0]); v = float(r.uniform(lo, hi)) * k
        self.registro["segni"][nome] = {"intensita": round(v, 5), "motivo": s["motivo"]}; return v

    def conta(self, nome):
        s = self.dati["segni"][nome]; k = self._forza(s); lo, hi = s["conteggio"]
        n = int(round(self.caso("conta:" + nome).uniform(lo, hi + 0.999) * k)) if k > 0 else 0
        n = max(0, min(n, int(np.ceil(hi * max(k, 1))))); self.registro["segni"][nome] = {"conteggio": n, "motivo": s["motivo"]}; return n

    def intensita(self, nome, r):
        """Valore per un singolo esemplare (es. ogni perno): estratto con r e moltiplicato dal cursore."""
        s = self.dati["segni"][nome]; lo, hi = s["intensita"]; return float(r.uniform(lo, hi)) * self._forza(s)
