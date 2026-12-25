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
                    for k in ("preferenze", "scelte", "cursori", "cursori_per", "dove_puo_stare", "lusso"):
                        if k not in s and k in vecchia: s[k] = vecchia[k]
                per_id[s["id"]] = s
    return list(per_id.values())

_SCALE = None
def scale_gradini():
    """Gradini delle scale ordinali (ricerca-reale/variabili.json): {"V-LUS": [("misero", 0.0), …], …}."""
    global _SCALE
    if _SCALE is None:
        from regole import RICERCA
        _SCALE = {}
        p = os.path.join(RICERCA, "variabili.json")
        if os.path.exists(p):
            for v in _json(p).get("variabili", []):
                if v.get("scala") and isinstance(v.get("valori_ammessi"), list) and isinstance(v.get("valori"), list):
                    _SCALE[v["codice"]] = list(zip(v["valori_ammessi"], v["valori"]))
    return _SCALE

def fattore_sposta(codice, fatt, nome, caso_medio=""):
    """Fattore di «sposta» per il gradino «nome» della scala: i gradini scritti dallo studio, più il gradino del caso medio
    a 1, interpolati in linea sui valori 0-1 della scala (regola del thread della ricerca, 24/12); fuori dagli estremi resta l'estremo."""
    if nome in fatt: return float(fatt[nome])
    gr = scale_gradini().get(codice)
    if not gr: return 1.0
    val = dict(gr)
    if nome not in val: return 1.0
    pts = {val[k]: float(v) for k, v in fatt.items() if k in val}
    medio = next((k for k, _ in gr if k in str(caso_medio).replace(",", " ").split()), None)
    if medio is not None and val[medio] not in pts: pts[val[medio]] = 1.0
    if not pts: return 1.0
    xs = sorted(pts); return float(np.interp(val[nome], xs, [pts[x] for x in xs]))

def gradino(codice, valore):
    """Nome del gradino più vicino al valore 0-1 su una scala ordinale (es. lusso 0,42 → «borghese»)."""
    g = scale_gradini().get(codice)
    return min(g, key=lambda x: abs(x[1] - valore))[0] if g else None

def mappa_variabili(pezzo):
    """{gruppo: "sezione.variabile"} delle variabili del pezzo: quelle nominate in regole/<pezzo>.json «variabili.gruppi» e,
    con «tutte»: true, ogni altra variabile a valori della scheda (salvo le «salta», es. il legno che è un materiale)."""
    from regole import RICERCA
    pr = os.path.join(CARTELLA_REGOLE, f"{pezzo}.json")
    if not os.path.exists(pr): return {}
    conf = _json(pr).get("variabili")
    if not conf: return {}
    mappa = dict(conf.get("gruppi", {}))
    pf = os.path.join(RICERCA, conf["file"])
    if conf.get("tutte") and os.path.exists(pf):
        nominati = set(mappa.values())
        for sez, voci in _json(pf)["sezioni"].items():
            for v in voci:
                k = f"{sez}.{v['id']}"
                if "valori" not in v or "/" in str(v.get("rimanda") or "") or k in nominati or v["id"] in conf.get("salta", []): continue
                mappa.setdefault(v["id"], k)
    return mappa

def schede_da_variabili(pezzo, gruppo):
    """Valori di una variabile della scheda-variabili del pezzo (regole/<pezzo>.json, campo «variabili») resi come schede:
    id «<gruppo>.<valore>», peso = frequenza, «sposta» e «esclude_con» come li scrive lo studio. Una scheda d'uso con lo
    stesso id (regole/schede/<gruppo>/) aggiunge i suoi effetti (campi, parti, dove_puo_stare, lusso…)."""
    from regole import RICERCA
    pr = os.path.join(CARTELLA_REGOLE, f"{pezzo}.json")
    if not os.path.exists(pr): return None
    conf = _json(pr).get("variabili")
    mappa = mappa_variabili(pezzo)
    if not conf or gruppo not in mappa: return None
    pf = os.path.join(RICERCA, conf["file"])
    if not os.path.exists(pf): return None
    sez, var = mappa[gruppo].split(".", 1)
    voce = next((v for v in _json(pf)["sezioni"].get(sez, []) if v.get("id") == var), None)
    if voce is None: return None
    out = []
    for x in voce.get("valori", []):
        out.append({"formato": "scheda/1", "id": f"{gruppo}.{x['id']}", "gruppo": gruppo, "titolo": x["id"].replace("_", " "),
                    "peso": float(x.get("frequenza", 0)), "sposta": x.get("sposta", {}),
                    # solo le esclusioni strutturali a lista; un «esclude_con» a dizionario sulle scale (es. {"V-MES": {"chiesa": 4}})
                    # è un peso di scala dello studio: resta in «esclude_scale», letto ma non applicato come esclusione
                    "esclude_con": (x["esclude_con"] if isinstance(x.get("esclude_con"), list) else []) + (conf.get("esclude_con") or {}).get(f"{gruppo}.{x['id']}", []),
                    "esclude_scale": x["esclude_con"] if isinstance(x.get("esclude_con"), dict) else {},
                    "fonte": x.get("fonte"), "nota": x.get("nota"), "si_applica": [pezzo], "da_variabili": conf["file"],
                    "caso_medio": _json(pf).get("caso_medio", ""),
                    "insieme": str(voce.get("tipo") or "").startswith("insieme") or gruppo in conf.get("insieme", [])})
    return out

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
    dv = schede_da_variabili(pezzo, gruppo)
    if dv is not None:
        uso = {c["id"]: c for c in _schede_del_gruppo(gruppo)}
        for c in dv:
            if c["id"] in uso:
                extra = copy.deepcopy(uso[c["id"]]); extra.pop("peso", None); c.update({k: v for k, v in extra.items() if k != "id"})
        return dv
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
    def __init__(self, pezzo, seme, cursori=None, scelte=None, gruppi="tutti", pesi_stile=None, lusso=None, uso=None, scale=None, misure=None):
        super().__init__(pezzo, seme, cursori={})
        self.fisse = dict(misure or {})          # misure fissate da chi chiama (es. lunghezza della panca = posti × 0,55 m)
        if lusso is None and os.environ.get("LUSSO", "") != "": lusso = float(os.environ["LUSSO"])
        _pl = os.path.join(CARTELLA_REGOLE, "lusso.json"); _L = _json(_pl) if os.path.exists(_pl) else {}
        self._scarto = _L.get("scarto", {}).get("valore", 0.1)
        self.lusso_estratto = lusso is None
        if lusso is None:
            # senza cursore il lusso si estrae PRIMA di tutto dal seme: livello, tipo e legno lo seguono insieme
            # (prima ogni gruppo era estratto per conto suo e usciva una panca «regale»)
            e = _L.get("estrazione", {"campo": [0, 1], "moda": 0.3})
            lusso = float(self.caso("lusso:estratto").triangular(e["campo"][0], e["moda"], e["campo"][1]))
        self.lusso = min(max(float(lusso), 0.0), 1.0)
        # funzione nel contesto (Nico 24/12: poltrone e divani mai attorno alla tavola): filtra con «dove_puo_stare»
        self.uso = uso or os.environ.get("USO") or None
        self.scale = dict(scale or {}); self.scale["V-LUS"] = gradino("V-LUS", self.lusso) or self.scale.get("V-LUS")
        self.pezzo_ = pezzo
        self._utente_cur = json.loads(os.environ.get("CURSORI", "{}") or "{}") if cursori is None else cursori
        self._scelte = scelte if scelte is not None else json.loads(os.environ.get("SCHEDE", "{}") or "{}")
        self._pesi_stile = pesi_stile or {}
        d = copy.deepcopy(self.dati); self.dati = d
        self._conf = d.get("schede", {}); self.ordine = list(self._conf.get("ordine", []))
        self.variabili = mappa_variabili(pezzo)              # tutte le variabili della scheda dello studio
        self.ordine += [g for g in self.variabili if g not in self.ordine]
        self.chieste_non_costruibili = {}; self.non_costruibili = {}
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
                self.non_costruibili[g] = [x.split(".", 1)[-1] for x in fuori]
                ch = scelte.get(g)
                if isinstance(ch, str):
                    chi = ch if "." in ch else f"{g}.{ch}"
                    if chi in fuori:
                        self.chieste_non_costruibili[g] = chi.split(".", 1)[-1]
                        self.avvisi.append(f"{g}: chiesto «{chi.split('.', 1)[-1]}», che la forma non sa ancora costruire: estraggo fra i costruibili e lo scrivo nel registro")
                cand = [c for c in cand if c["id"] in pronti]
            # stoffa adatta alla parte (tovaglia di lino, imbottitura di lana o velluto): «per_parte» dei tessuti
            if g == "tessuto" and conf.get("tessuto_per"):
                adatti = [c for c in cand if conf["tessuto_per"] in c.get("per_parte", [conf["tessuto_per"]])]
                if adatti: cand = adatti
            # 1. funzione nel contesto: «dove_puo_stare» (ammessi / esclusi) contro l'uso chiesto dalla scena
            if self.uso:
                def _ammessa(c):
                    dp = c.get("dove_puo_stare") or {}
                    if self.uso in dp.get("esclusi", []): return False
                    return not dp.get("ammessi") or self.uso in dp["ammessi"]
                via = [c["id"] for c in cand if not _ammessa(c)]
                if via and len(via) < len(cand):
                    cand = [c for c in cand if _ammessa(c)]; self.avvisi.append(f"{g}: esclusi per «{self.uso}»: {', '.join(via)}")
            # combinazioni impossibili scritte dallo studio: «esclude_con» = ["<gruppo>=<valore>"], nei due versi
            scelti = {gg: u["id"].split(".", 1)[-1] for gg, u in self.usate.items()}
            def _compatibile(c):
                for e in c.get("esclude_con", []):
                    gg, _, vv = e.partition("="); gg = gg.split(".")[-1]
                    if scelti.get(gg) == vv: return False
                for gg, u in self.usate.items():
                    for e in u.get("esclude_con", []):
                        g2, _, v2 = e.partition("=")
                        if g2.split(".")[-1] == g and c["id"].split(".", 1)[-1] == v2: return False
                return True
            ok = [c for c in cand if _compatibile(c)]
            if ok and len(ok) < len(cand): cand = ok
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
            dv_ = ((self.dati.get("variabili") or {}).get("deriva") or {}).get(g)
            if scelta is None and dv_:          # variabile che segue un'altra già scelta (es. posti dal tipo)
                u_ = self.usate.get(dv_["da"]); scelta = dv_["mappa"].get((u_ or {}).get("id"), dv_.get("altrimenti"))
            if scelta and "." not in scelta: scelta = f"{g}.{scelta}" if g != "materiale" else f"{conf.get('materiale')}.{scelta}"
            col_lusso = [c for c in cand if "lusso" in c]
            def _peso(c):     # frequenza dello studio × «sposta» delle scale del contesto (lusso, epoca, mestiere…)
                p = max(0.0, c.get("peso", 1.0) + pref.get(g, {}).get(c["id"], 0.0))
                for cod, fatt in (c.get("sposta") or {}).items():
                    gr = self.scale.get(cod)
                    if gr is not None: p *= fattore_sposta(cod, fatt, gr, c.get("caso_medio", ""))
                return p
            if cand and cand[0].get("insieme"):
                # variabile «insieme» (oggetti sopra il tavolo): ogni valore c'è o no, con probabilità = peso spostato
                forzati = scelte.get(g)
                if isinstance(forzati, list): pres = [c for c in cand if c["id"].split(".", 1)[-1] in forzati or c["id"] in forzati]
                else:
                    rr = self.caso("insieme:" + g); pres = [c for c in cand if rr.random() < min(1.0, _peso(c))]
                self.usate[g] = {"id": g + "." + "+".join(c["id"].split(".", 1)[-1] for c in pres) if pres else g + ".nessuno",
                                 "titolo": ", ".join(c["titolo"] for c in pres) or "nessuno", "perche": "insieme (ogni valore col suo peso)",
                                 "insieme": [c["id"].split(".", 1)[-1] for c in pres]}
                for c in pres: self.parti |= set(c.get("parti", {}).get("aggiungi", []))
                continue
            if scelta in ids: s = cand[ids.index(scelta)]; perche = "scelta del master"
            elif cand[0].get("da_variabili"):
                pesi = np.array([_peso(c) for c in cand])
                if pesi.sum() <= 0: pesi = np.ones(len(cand))
                s = cand[int(self.caso("scheda:" + g).choice(len(cand), p=pesi / pesi.sum()))]
                perche = f"variabile dello studio (frequenza × scale: {self.scale.get('V-LUS')})"
            elif self.lusso is not None and col_lusso:
                # cursore del lusso: la scheda più vicina al cursore + scarto fisso del seme (le preferenze avvicinano un poco)
                mira = self.lusso + self.caso("lusso:" + g).normal(0, self._scarto)
                s = min(col_lusso, key=lambda c: abs(c["lusso"] - mira) - 0.08 * pref.get(g, {}).get(c["id"], 0.0))
                perche = f"lusso {self.lusso:.2f} (mira {mira:.2f})"
            else:
                pesi = np.array([max(0.0, c.get("peso", 1.0) + pref.get(g, {}).get(c["id"], 0.0)) for c in cand])
                if pesi.sum() <= 0: pesi = np.ones(len(cand))
                s = cand[int(self.caso("scheda:" + g).choice(len(cand), p=pesi / pesi.sum()))]; perche = "estratta (pesi + preferenze)"
            self.usate[g] = {"id": s["id"], "titolo": s["titolo"], "perche": perche, "esclude_con": s.get("esclude_con", [])}
            if g == "materiale": self.materiale = s
            if g == "tessuto": self.tessuto = s
            for k, v in s.get("campi", {}).items():
                m = d.setdefault("misure", {}).setdefault(k, {"campo": [v.get("campo", [0, 0])[0]] * 2, "moda": 0})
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
        self.registro["lusso"] = self.lusso; self.registro["lusso_estratto"] = self.lusso_estratto; self.registro["uso"] = self.uso
        self.registro["scale"] = self.scale
        pr_ = self._conf.get("pronti", {}); var = {}
        for g, k in self.variabili.items():
            u = self.usate.get(g); val = (u or {}).get("insieme") if (u or {}).get("insieme") is not None else ((u or {}).get("id", "").split(".", 1)[-1] or None)
            if g in pr_: stato = "costruito" if (isinstance(val, list) and all(f"{g}.{x}" in pr_[g] for x in val)) or f"{g}.{val}" in pr_[g] else "non costruibile"
            else: stato = "scelto, la forma non lo costruisce ancora"
            var[g] = {"variabile": k, "valore": val, "stato": stato}
            if g in self.non_costruibili: var[g]["valori_non_costruibili"] = self.non_costruibili[g]
            if g in self.chieste_non_costruibili: var[g]["chiesto_non_costruibile"] = self.chieste_non_costruibili[g]
        vconf = (self.dati.get("variabili") or {})
        for gv, gs in vconf.get("equivalenze", {}).items():          # variabili dello studio rese dalle schede d'uso
            u = self.usate.get(gs)
            var.setdefault(gv, {"variabile": gv, "valore": (u or {}).get("id"), "stato": f"dalle schede d'uso («{gs}»)" if u else "nessuna scheda"})
        if var: self.registro["variabili"] = var

    def scheda(self, gruppo):
        """Nome breve della scheda usata nel gruppo (es. «a-sciabola»)."""
        u = self.usate.get(gruppo); return u["id"].split(".")[-1] if u else None

    def parte(self, nome): return nome in self.parti

    def misura(self, nome):
        if nome in self.fisse:
            self.caso("misura:" + nome).random(); v = float(self.fisse[nome]); self.registro["misure"][nome] = round(v, 4)
            self.registro.setdefault("misure_fissate", {})[nome] = v; return v
        return super().misura(nome)

    def insieme(self, gruppo):
        """Valori presenti di una variabile «insieme» (es. oggetti sopra il tavolo)."""
        return list((self.usate.get(gruppo) or {}).get("insieme", []))
