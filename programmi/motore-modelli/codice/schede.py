# Risolutore delle schede (scheda/1, materiale/1): struttura minima del pezzo + schede che si portano dietro le loro regole.
# Precedenze in regole/schede/LEGGIMI.md. Uso:
#   R = RegoleSchede("sedia", seme)        # scelte del master in SCHEDE='{"livello":"sedia.livello.lussuosa"}', cursori in CURSORI
#   R.scheda("gambe") -> "squadrate" ; R.parte("braccioli") -> True/False ; R.materiale -> dict del legno
import json, os, glob, copy
import numpy as np
from regole import Regole, CARTELLA_REGOLE, leggi_cursori, CURSORI

def _json(p): return json.load(open(p, encoding="utf-8"))

def _altre():
    p = os.path.join(CARTELLA_REGOLE, "schede", "altre-cartelle.json")
    from regole import RICERCA
    cart = [c if os.path.isabs(c) else os.path.join(RICERCA, c) for c in (_json(p)["cartelle"] if os.path.exists(p) else [])]
    return [c for c in cart if os.path.isdir(c)]

_FILE_ALTRE = None
def _file_altre():
    """Tutti i .json delle cartelle degli studi, letti una volta sola per processo (prima: una ricerca ricorsiva per gruppo)."""
    global _FILE_ALTRE
    if _FILE_ALTRE is None:
        _FILE_ALTRE = []
        for c in _altre():
            for f in sorted(glob.glob(os.path.join(c, "**", "*.json"), recursive=True)):
                try: _FILE_ALTRE.append((f, _json(f)))
                except Exception: pass
    return _FILE_ALTRE

def _schede_del_gruppo(gruppo):
    """Schede del gruppo: regole/schede/<gruppo>/ più le cartelle degli studi (altre-cartelle.json); a parità di id vince lo studio."""
    per_id = {}
    for f in sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "schede", gruppo, "*.json"))):
        s = _json(f); per_id[s["id"]] = s
    for f, s in _file_altre():
            s = copy.deepcopy(s)
            if isinstance(s, dict) and s.get("gruppo") == gruppo and "id" in s:
                # a parità di id vince lo studio; i campi che lo studio non dà restano quelli della scheda d'uso
                vecchia = per_id.get(s["id"], {})
                if vecchia:
                    s["campi"] = {**vecchia.get("campi", {}), **s.get("campi", {})}
                    for k in ("preferenze", "scelte", "cursori", "cursori_per"):
                        if k not in s and k in vecchia: s[k] = vecchia[k]
                per_id[s["id"]] = s
    return list(per_id.values())

def candidate(pezzo, gruppo, famiglia_materiale=None):
    """Schede del gruppo valide per il pezzo, con si_applica che contiene il pezzo o «*».
    I gruppi «materiale» e «tessuto» leggono regole/materiali/<famiglia>-*.json."""
    if gruppo in ("materiale", "tessuto"):
        fam = famiglia_materiale if gruppo == "materiale" else "tessuto"
        per_id = {}
        for f in sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", f"{fam}-*.json"))):
            m = _json(f); per_id[m["id"]] = m
        for f, m in _file_altre():                                              # materiali degli studi accanto a quelli d'uso
            if os.path.basename(f).startswith(fam + "-") and isinstance(m, dict) and "id" in m: per_id[m["id"]] = copy.deepcopy(m)
        return list(per_id.values())
    out = []
    for s in _schede_del_gruppo(gruppo):
        si = s.get("si_applica", ["*"])
        if "*" in si or pezzo in si:
            # regole proprie del pezzo (per_pezzo) sopra quelle comuni a tutti i pezzi
            spec = s.get("per_pezzo", {}).get(pezzo, {})
            for k, v in spec.items():
                if isinstance(v, dict) and isinstance(s.get(k), dict): s[k] = {**s[k], **v}
                else: s[k] = v
            out.append(s)
    return out

class RegoleSchede(Regole):
    """Risolve le schede a FASI, così la catena può farlo in anelli diversi:
    l'anello «scelta del materiale» risolve i gruppi fino al materiale (stato, livello, materiale),
    l'anello «struttura» risolve gli altri. Senza «gruppi» risolve tutto subito (uso diretto, come prima)."""
    def __init__(self, pezzo, seme, cursori=None, scelte=None, gruppi="tutti", pesi_stile=None, lusso=None):
        super().__init__(pezzo, seme, cursori={})
        if lusso is None and os.environ.get("LUSSO", "") != "": lusso = float(os.environ["LUSSO"])
        self.lusso = None if lusso is None else min(max(float(lusso), 0.0), 1.0)
        _pl = os.path.join(CARTELLA_REGOLE, "lusso.json")
        self._scarto = _json(_pl)["scarto"]["valore"] if os.path.exists(_pl) else 0.1
        self.pezzo_ = pezzo
        self._utente_cur = json.loads(os.environ.get("CURSORI", "{}") or "{}") if cursori is None else cursori
        self._scelte = scelte if scelte is not None else json.loads(os.environ.get("SCHEDE", "{}") or "{}")
        self._pesi_stile = pesi_stile or {}
        d = copy.deepcopy(self.dati); self.dati = d
        self._conf = d.get("schede", {}); self.ordine = list(self._conf.get("ordine", []))
        self.usate = {}; self.parti = set(d.get("parti", [])); self.avvisi = []; self.materiale = None; self.tessuto = None
        self._pref = {}; self._cur = {k: c["predefinito"] for k, c in CURSORI.items()}; self._cur_per = {}; self.fatti = []
        self.cursori = dict(self._cur)
        if gruppi == "tutti": self.risolvi(self.ordine); self.chiudi()

    def gruppi_fino_a(self, gruppo):
        """Gruppi dell'ordine fino a «gruppo» compreso (per l'anello della scelta del materiale)."""
        return self.ordine[: self.ordine.index(gruppo) + 1] if gruppo in self.ordine else []

    def risolvi(self, gruppi):
        d = self.dati; conf = self._conf; scelte = self._scelte; pref = self._pref; cur = self._cur; cur_per = self._cur_per
        for g in gruppi:
            if g in self.fatti: continue
            self.fatti.append(g)
            cand = candidate(self.pezzo_, g, conf.get("materiale"))
            pronti = conf.get("pronti", {}).get(g)          # schede che la forma sa già costruire (le altre aspettano, con avviso)
            if pronti is not None:
                fuori = [c["id"] for c in cand if c["id"] not in pronti]
                if fuori: self.avvisi.append(f"{g}: {len(fuori)} schede non ancora costruibili dalla forma ({', '.join(fuori)})")
                cand = [c for c in cand if c["id"] in pronti]
            # «quando»: la scheda vale solo se i gruppi già scelti hanno una di quelle schede (es. graticcio solo con muro.graticcio)
            def _vale(c):
                for gq, ammessi in c.get("quando", {}).items():
                    u = self.usate.get(gq)
                    if u is None or u["id"] not in ammessi: return False
                return True
            esclusi = [c["id"] for c in cand if not _vale(c)]
            if esclusi and len(esclusi) < len(cand): cand = [c for c in cand if _vale(c)]
            elif esclusi: self.avvisi.append(f"{g}: nessuna scheda soddisfa «quando», le tengo tutte")
            if not cand: continue
            ids = [c["id"] for c in cand]
            scelta = scelte.get(g)
            if scelta and "." not in scelta: scelta = f"{g}.{scelta}" if g != "materiale" else f"{conf.get('materiale')}.{scelta}"
            col_lusso = [c for c in cand if "lusso" in c]
            if scelta in ids: s = cand[ids.index(scelta)]; perche = "scelta del master"
            elif self.lusso is not None and col_lusso:
                # cursore del lusso: la scheda più vicina al cursore + scarto fisso del seme (le preferenze avvicinano un poco)
                mira = self.lusso + self.caso("lusso:" + g).normal(0, self._scarto)
                s = min(col_lusso, key=lambda c: abs(c["lusso"] - mira) - 0.08 * pref.get(g, {}).get(c["id"], 0.0))
                perche = f"lusso {self.lusso:.2f} (mira {mira:.2f})"
            else:
                pesi = np.array([max(0.0, c.get("peso", 1.0) + pref.get(g, {}).get(c["id"], 0.0)) for c in cand])
                if pesi.sum() <= 0: pesi = np.ones(len(cand))
                s = cand[int(self.caso("scheda:" + g).choice(len(cand), p=pesi / pesi.sum()))]; perche = "estratta (pesi + preferenze)"
            self.usate[g] = {"id": s["id"], "titolo": s["titolo"], "perche": perche}
            if g == "materiale": self.materiale = s
            if g == "tessuto": self.tessuto = s
            for k, v in s.get("campi", {}).items():
                m = d["misure"].setdefault(k, {"campo": [v.get("campo", [0, 0])[0]] * 2, "moda": 0})
                if "campo" in v: m["campo"] = list(v["campo"]); m["moda"] = v.get("moda", sum(v["campo"]) / 2); m["fonte"] = v.get("fonte", s["id"])
                if "per" in v: m["campo"] = [x * v["per"] for x in m["campo"]]; m["moda"] = m.get("moda", sum(m["campo"]) / 2) * v["per"] if "moda" in m else None
                if "somma" in v: m["campo"] = [x + v["somma"] for x in m["campo"]]; m["moda"] = m["moda"] + v["somma"]
                m.setdefault("da_schede", []).append(s["id"])
            for k, v in s.get("scelte", {}).items():
                if k not in d.get("struttura", {}): continue
                st = d["struttura"][k]; ops = list(st["opzioni"]); pesi = list(st["pesi"])
                tieni = [i for i, o in enumerate(ops) if (("solo" not in v) or (o in v["solo"])) and (o not in v.get("esclude", []))]
                if not tieni: self.avvisi.append(f"{s['id']}: il vincolo su «{k}» non lascia opzioni, vince lui"); tieni = [i for i, o in enumerate(ops) if o in v.get("solo", ops)]
                for o, n in v.get("conteggi", {}).items():
                    for i, op in enumerate(ops):
                        if str(op) == str(o): pesi[i] = max(0.0, pesi[i] + n)
                st["opzioni"] = [ops[i] for i in tieni]; st["pesi"] = [pesi[i] for i in tieni]
            # «vincoli»: limiti duri sulle misure, <misura>_minima / <misura>_massima (es. pendenza_minima della copertura)
            for k, v in s.get("vincoli", {}).items():
                for suff, lato in (("_minima", 0), ("_massima", 1)):
                    if k.endswith(suff) and isinstance(v, (int, float)) and k[: -len(suff)] in d["misure"]:
                        m = d["misure"][k[: -len(suff)]]; c0, c1 = m["campo"]
                        m["campo"] = [max(c0, v), max(c1, v)] if lato == 0 else [min(c0, v), min(c1, v)]
                        if m.get("moda") is not None: m["moda"] = min(max(m["moda"], m["campo"][0]), m["campo"][1])
                        m.setdefault("da_schede", []).append(s["id"] + " (vincolo)")
            for gg, dd in s.get("preferenze", {}).items():
                for i_, n in dd.items(): pref.setdefault(gg, {})[i_] = pref.setdefault(gg, {}).get(i_, 0.0) + n
            self.parti |= set(s.get("parti", {}).get("aggiungi", [])); self.parti -= set(s.get("parti", {}).get("togli", []))
            cur.update(s.get("cursori", {}))
            for k, f in s.get("cursori_per", {}).items(): cur_per[k] = cur_per.get(k, 1.0) * f
        self.chiudi()

    def chiudi(self):
        """Cursori finali: preset delle schede < scelte del master; poi i moltiplicatori delle schede e i pesi dello stile."""
        cur = dict(self._cur)
        cur.update({k: float(v) for k, v in self._utente_cur.items() if k in CURSORI})      # il master vince sul preset
        for k, f in self._cur_per.items(): cur[k] = cur[k] * f
        for k, f in self._pesi_stile.items():
            if k in cur: cur[k] = cur[k] * f                                                  # lo stile calibra i pesi
        self.cursori = {k: min(max(v, CURSORI[k]["campo"][0]), CURSORI[k]["campo"][1]) for k, v in cur.items()}
        self.registro["cursori"] = self.cursori
        self.registro["schede"] = {"usate": self.usate, "parti": sorted(self.parti), "avvisi": self.avvisi}
        self.registro["lusso"] = self.lusso

    def scheda(self, gruppo):
        """Nome breve della scheda usata nel gruppo (es. «a-sciabola»)."""
        u = self.usate.get(gruppo); return u["id"].split(".")[-1] if u else None

    def parte(self, nome): return nome in self.parti
