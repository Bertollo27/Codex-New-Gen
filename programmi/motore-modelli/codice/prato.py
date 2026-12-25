# Manto erboso a regole (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio» (gruppo G6).
# Variabili dalla scheda ricerca-reale/schede-variabili/manto_erboso.json (tipo, piante, fiori, segni, posto, colore,
# stagione); numeri in regole/prato.json; geometria comune in vegetali.py (carte, foglie, raccolta, esportazione).
# Metodo delle carte (come nei campi e nei giochi): ciuffi d'erba = carte incrociate con steli disegnati in un atlante RGBA;
# rosette (piantaggine, tarassaco, romice, bardana) e fiori in 3D; terreno a griglia con la terra nuda dove si passa.
# Catena: scelte → zolla di terreno (rilievo, sentiero, solchi, pozzanghere, talpe) → dove cresce l'erba (copertura) →
# carte d'erba del tipo e della stagione → piante alte (ortiche, cardi, pannocchie) → rosette → fiori → segni (sterco,
# sassi, foglie cadute) → posto (muro a nord, strada lungo x, aia).
# Uso: python3 prato.py SEME CARTELLA   (SCHEDE='{"tipo":"erba_alta","fiori":"papaveri"}')  -> CARTELLA/prato.blend + prato.json
# Per le scene: costruisci(posizione, lato, seme, scelte, stagione, racc, terreno, contesto).
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "prato"
CARTE_SCALA = 1.0     # meno ciuffi d'erba per m² nelle scene grandi
FIORI_SCALA = 1.0     # meno fiori 3D per m² nelle scene grandi
PASSO_SCALA = 1.0     # le scene grandi (frutteto, sterpaglia) allargano la griglia del terreno: 2 = maglia da 8 cm

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

# ------------------------------------------------------------------------------------------------ scelte
def scegli(R, sv, forzate, scale):
    s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(escludi))
    def insieme(nome, sez, vid, nessuno, escludi=()):
        if nome in forzate: v = forzate[nome]; return [x for x in (v if isinstance(v, list) else [v]) if x != nessuno]
        r = R.caso("var:" + nome); out = []
        for x in vg.variabile(sv, sez, vid)["valori"]:               # un dado per valore: presenze indipendenti
            if x["id"] != nessuno and x["id"] not in escludi and r.random() < x["frequenza"] * 1.3: out.append(x["id"])
        return out[:3]
    s["stagione"] = una("stagione", "materiali_finitura_decoro", "stagione")
    s["tipo"] = una("tipo", "forma_base", "tipo", escludi=(("prato_falciato", "erba_alta") if s["stagione"] == "inverno" else ()))
    pp = {"erbacce_ai_muri": ["piede_dei_muri"], "erba_calpestata_a_chiazze": ["bordo_strada", "aia_e_cortile"]}.get(s["tipo"])
    s["piante"] = una("piante", "struttura", "piante", escludi=(("ortiche_e_romice", "cardi_e_bardana") if s["tipo"] in ("prato_rasato_dal_pascolo", "prato_falciato") else ()))
    if s["piante"] == "ortiche_e_romice" and not pp: pp = ["piede_dei_muri", "aia_e_cortile"]      # nitrofile: letame e muri
    s["posto"] = una("posto", "attorno", "posto", ammessi=pp)
    ef = []                                                       # fiori di stagione (coerenza fiori_di_stagione, falciato)
    if s["stagione"] == "inverno": ef = ["margherite_e_trifoglio", "tarassaco", "ranuncoli", "papaveri", "fiordalisi_e_camomilla"]
    elif s["stagione"] == "primavera": ef = ["papaveri", "fiordalisi_e_camomilla"]
    elif s["stagione"] == "autunno": ef = ["tarassaco", "papaveri", "fiordalisi_e_camomilla"]
    else: ef = ["tarassaco"]
    if s["tipo"] == "prato_falciato": ef += ["tarassaco", "ranuncoli", "papaveri", "fiordalisi_e_camomilla"]
    s["fiori"] = una("fiori", "sopra_addosso", "fiori", escludi=tuple(ef))
    es = []
    if s["posto"] not in ("bordo_strada", "aia_e_cortile"): es.append("solchi_di_ruote")
    if s["tipo"] not in ("prato_rasato_dal_pascolo",) and s["posto"] != "aia_e_cortile": es.append("sterco")
    if s["stagione"] not in ("autunno", "inverno"): es.append("foglie_cadute")
    s["segni"] = insieme("segni", "sopra_addosso", "segni", "niente", escludi=tuple(es))
    ec = ["verde_scuro_umido"] if s["stagione"] == "estate" and s["tipo"] == "prato_falciato" else []
    s["colore"] = una("colore", "materiali_finitura_decoro", "colore", escludi=tuple(ec))
    return s

# ------------------------------------------------------------------------------------------------ atlanti delle carte
def tela_erba(rng, tipo, pal, n=4, cella=256, spighe=0.0, secco=0.0):
    """Atlante RGBA n×n di ciuffi disegnati dal basso della cella. tipo: fili (graminacee), stoppia, ortica, cardo,
    pannocchia (romice), trifoglio, fieno. pal = tinte sRGB 0-1; secco = quota di fili con la punta secca."""
    from PIL import Image, ImageDraw
    k = 2; C = cella * k; im = Image.new("RGBA", (n * C, n * C), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    P = [np.asarray(c, float) for c in pal]
    def tinta(c, f=1.0, a=255): c = np.clip(np.asarray(c) * f, 0, 1); return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), a)
    def lama(x0, y0, h, w, cur, col, colp):
        t = np.linspace(0, 1, 9); xs = x0 + cur * h * t ** 2; ys = y0 - h * t * (1 - 0.15 * abs(cur) * t)
        ww = w * (1 - t) ** 0.8 + 0.6
        L = [(xs[i] - ww[i], ys[i]) for i in range(9)] + [(xs[i] + ww[i], ys[i]) for i in range(8, -1, -1)]
        dr.polygon(L, fill=col)
        dr.line([(xs[i], ys[i]) for i in range(4, 9)], fill=colp, width=max(1, int(w * 0.5)))        # punta più chiara o secca
        return xs[-1], ys[-1]
    for v in range(n * n):
        ox, oy = (v % n) * C, (v // n) * C; base = oy + C - 2
        if tipo in ("fili", "stoppia", "fieno"):
            nf = int(rng.integers(45, 90)) if tipo == "fili" else int(rng.integers(60, 110))
            for _ in range(nf):
                x0 = ox + C * (0.5 + rng.normal(0, 0.18)); c = P[int(rng.integers(len(P)))] * rng.uniform(0.75, 1.15)
                if tipo == "fili":
                    h = C * rng.uniform(0.45, 0.98); cur = rng.normal(0, 0.35) + (x0 - ox - C / 2) / C
                    cp = np.array([0.7, 0.62, 0.38]) if rng.random() < secco else c * 1.2
                    xe, ye = lama(x0, base, h, C * rng.uniform(0.006, 0.014), cur, tinta(c * 0.75), tinta(cp))
                elif tipo == "stoppia":
                    h = C * rng.uniform(0.35, 0.8); dr.line([(x0, base), (x0 + rng.normal(0, 2), base - h)], fill=tinta([0.72, 0.66, 0.4], rng.uniform(0.8, 1.1)), width=int(rng.integers(2, 4)))
                    if rng.random() < 0.4: lama(x0 + rng.normal(0, 4), base, C * rng.uniform(0.2, 0.5), C * 0.008, rng.normal(0, 0.3), tinta(c), tinta(c * 1.2))   # ricaccio verde
                else:     # fieno: steli secchi distesi e intrecciati
                    y = oy + C * rng.uniform(0.35, 0.98); x1 = ox + C * rng.uniform(0, 1); a = rng.normal(0, 0.35); L = C * rng.uniform(0.3, 0.9)
                    dr.line([(x1, y), (x1 + np.cos(a) * L, y + np.sin(a) * L * 0.4)], fill=tinta(c * rng.uniform(0.75, 1.1)), width=int(rng.integers(2, 4)))
            if tipo == "fili" and spighe > 0:           # spighe di loglio e pannocchie di erba mazzolina in cima agli steli
                for _ in range(int(rng.integers(3, 9) * spighe * 2)):
                    x0 = ox + C * (0.5 + rng.normal(0, 0.15)); h = C * rng.uniform(0.75, 0.99); cur = rng.normal(0, 0.12)
                    xt, yt = x0 + cur * h, base - h; dr.line([(x0, base), (xt, yt)], fill=tinta(P[0] * 0.9), width=3)
                    col = tinta(np.array([0.62, 0.6, 0.4]) * rng.uniform(0.8, 1.1)) if rng.random() < 0.6 else tinta(P[0] * 1.15)
                    if rng.random() < 0.5:                  # spiga a spighette alterne
                        for j in range(int(rng.integers(7, 12))):
                            yy = yt + j * C * 0.022; s_ = 1 if j % 2 else -1
                            dr.ellipse([xt + s_ * 3 - 5, yy - 8, xt + s_ * 3 + 5, yy + 8], fill=col)
                    else:                                   # pannocchia a grappoli
                        for j in range(int(rng.integers(4, 8))):
                            a = rng.uniform(-1.2, 1.2); L = C * rng.uniform(0.03, 0.08); yy = yt + j * C * 0.03
                            xe, ye = xt + np.sin(a) * L, yy - np.cos(a) * L * 0.3; dr.line([(xt, yy), (xe, ye)], fill=col, width=2)
                            dr.ellipse([xe - 7, ye - 6, xe + 7, ye + 6], fill=col)
        elif tipo == "ortica":                          # Urtica dioica: fusti fitti, foglie opposte ovato-cordate appuntite, seghettate, pendenti; amenti
            def foglia_ortica(x, y, Lf, a, c):
                ux, uy = np.sin(a), np.cos(a) * 0.55 + 0.35                    # verso la punta: in fuori e in giù (pendente)
                nrm_ = np.hypot(ux, uy); ux, uy = ux / nrm_, uy / nrm_; px_, py_ = -uy, ux
                lato1, lato2 = [], []
                for j in range(13):
                    t = j / 12; w = Lf * 0.36 * (np.sin(np.pi * min(1, t * 1.25)) if t < 0.8 else (1 - t) / 0.2 * np.sin(np.pi * 0.8 * 1.25)) * (1 + 0.15 * (j % 2))
                    if t < 0.12: w = Lf * 0.36 * t / 0.12 * 0.9 + Lf * 0.05                        # base cordata
                    cx_, cy_ = x + ux * Lf * t, y + uy * Lf * t
                    lato1.append((cx_ + px_ * w, cy_ + py_ * w)); lato2.append((cx_ - px_ * w, cy_ - py_ * w))
                dr.polygon(lato1 + lato2[::-1], fill=tinta(c)); dr.line([(x, y), (x + ux * Lf, y + uy * Lf)], fill=tinta(c * 0.65), width=2)
                for j in (3, 5, 7): t = j / 12; cx_, cy_ = x + ux * Lf * t, y + uy * Lf * t; dr.line([(cx_, cy_), (cx_ + (px_ + ux) * Lf * 0.18, cy_ + (py_ + uy) * Lf * 0.18)], fill=tinta(c * 0.75), width=1); dr.line([(cx_, cy_), (cx_ + (-px_ + ux) * Lf * 0.18, cy_ + (-py_ + uy) * Lf * 0.18)], fill=tinta(c * 0.75), width=1)
            for _ in range(int(rng.integers(4, 8))):
                x0 = ox + C * rng.uniform(0.2, 0.8); h = C * rng.uniform(0.6, 0.97); cur = rng.normal(0, 0.08)
                pts = [(x0 + cur * h * t * t, base - h * t) for t in np.linspace(0, 1, 16)]
                dr.line(pts, fill=tinta(P[0] * 0.6), width=5)
                for i in range(3, 16):
                    x, y = pts[i]; Lf = C * rng.uniform(0.09, 0.14) * (1.15 - i / 18); c = P[int(rng.integers(len(P)))] * rng.uniform(0.6, 0.95)
                    rot = 0.5 if i % 2 else 1.25                                      # coppie incrociate: una di lato, una di fronte (più corta)
                    for sg in (-1, 1):
                        foglia_ortica(x, y, Lf * (1.0 if i % 2 else 0.7), sg * rot, c * (1.0 if i % 2 else 0.85))
                        if i > 6 and rng.random() < 0.45:
                            for kk in range(3): dr.line([(x, y), (x + sg * C * rng.uniform(0.02, 0.05), y + C * rng.uniform(0.05, 0.09))], fill=tinta([0.42, 0.48, 0.24]), width=3)
        elif tipo == "cardo":                           # fusto alato e spinoso, foglie lobate spinose, capolini porpora
            x0 = ox + C * 0.5; h = C * rng.uniform(0.85, 0.97); pts = [(x0 + rng.normal(0, 3), base - h * t) for t in np.linspace(0, 1, 10)]
            dr.line(pts, fill=tinta(P[0] * 0.8), width=6)
            for i in range(1, 9):
                x, y = pts[i]; Lf = C * 0.2 * (1.1 - i / 10)
                for sg in (-1, 1):
                    lob = [(x, y)]
                    for j in range(1, 7):
                        t = j / 6; lob.append((x + sg * Lf * t, y - Lf * 0.3 * t + (Lf * 0.12 if j % 2 else -Lf * 0.1)))
                    lob += [(x + sg * Lf, y - Lf * 0.3)] + [(x + sg * Lf * t, y - Lf * 0.3 * t + Lf * 0.04) for t in np.linspace(1, 0, 6)]
                    dr.polygon(lob, fill=tinta(P[1] * 0.85));
                    for j in range(1, 7, 2): t = j / 6; px, py = x + sg * Lf * t, y - Lf * 0.3 * t + Lf * 0.12; dr.line([(px, py), (px + sg * 6, py + 6)], fill=tinta([0.85, 0.82, 0.6]), width=1)
            for j in range(int(rng.integers(1, 4))):
                x, y = pts[-1][0] + rng.normal(0, C * 0.05), pts[-1][1] + abs(rng.normal(0, C * 0.03))
                dr.ellipse([x - 14, y - 2, x + 14, y + 24], fill=tinta([0.36, 0.45, 0.22]))
                for a in np.linspace(-1.1, 1.1, 13): dr.line([(x, y + 4), (x + np.sin(a) * 18, y - np.cos(a) * 20)], fill=tinta([0.62, 0.22, 0.5]), width=3)
        elif tipo == "pannocchia":                      # romice: stelo rossastro, verticilli di frutti rugginosi
            x0 = ox + C * 0.5; h = C * rng.uniform(0.85, 0.98); dr.line([(x0, base), (x0 + rng.normal(0, 4), base - h)], fill=tinta([0.45, 0.25, 0.15]), width=6)
            for j in range(int(rng.integers(5, 9))):
                y = base - h * rng.uniform(0.4, 0.98); a = rng.choice([-1, 1]) * rng.uniform(0.3, 0.7); L = C * rng.uniform(0.08, 0.2)
                for t in np.linspace(0, 1, 9):
                    xx, yy = x0 + np.sin(a) * L * t, y - np.cos(a) * L * t; c = np.array([0.55, 0.3, 0.15]) * rng.uniform(0.7, 1.15)
                    dr.ellipse([xx - 5, yy - 4, xx + 5, yy + 4], fill=tinta(c))
                dr.line([(x0, y), (x0 + np.sin(a) * L, y - np.cos(a) * L)], fill=tinta([0.45, 0.25, 0.15]), width=2)
        elif tipo == "trifoglio":                       # tappeto di trifoglio bianco: foglie a tre, segno chiaro a V, capolini bianchi
            for _ in range(int(rng.integers(25, 40))):
                x0 = ox + C * rng.uniform(0.1, 0.9); h = C * rng.uniform(0.15, 0.6); xt = x0 + rng.normal(0, C * 0.05)
                dr.line([(x0, base), (xt, base - h)], fill=tinta(P[0] * 0.8), width=2); c = np.array([0.2, 0.38, 0.13]) * rng.uniform(0.85, 1.15)
                for a in (-0.9, 0.0, 0.9):
                    cx, cy = xt + np.sin(a) * C * 0.035, base - h - np.cos(a) * C * 0.03; r = C * rng.uniform(0.025, 0.035)
                    dr.ellipse([cx - r, cy - r * 0.85, cx + r, cy + r * 0.85], fill=tinta(c))
                    dr.arc([cx - r * 0.6, cy - r * 0.5, cx + r * 0.6, cy + r * 0.5], 200, 340, fill=tinta(c * 1.6), width=2)
                if rng.random() < 0.25:
                    hx = xt + rng.normal(0, 8); hy = base - h - C * rng.uniform(0.08, 0.2)
                    dr.line([(xt, base - h * 0.6), (hx, hy)], fill=tinta(P[0] * 0.8), width=2)
                    for _ in range(18): a = rng.uniform(0, 6.28); r = rng.uniform(0, 11); dr.ellipse([hx + np.cos(a) * r - 4, hy + np.sin(a) * r - 4, hx + np.cos(a) * r + 4, hy + np.sin(a) * r + 4], fill=tinta([0.96, 0.94, 0.88] if r < 8 else [0.85, 0.75, 0.65]))
    im = im.resize((n * cella, n * cella), Image.LANCZOS)
    return np.array(im)

# ------------------------------------------------------------------------------------------------ pezzi 3D
def _sfera(centri, raggi, sudd=1):
    import trimesh
    ic = trimesh.creation.icosphere(subdivisions=sudd); v0 = np.array(ic.vertices); f0 = np.array(ic.faces)
    n = len(centri); raggi = np.asarray(raggi, float).reshape(n, -1)
    if raggi.shape[1] == 1: raggi = np.repeat(raggi, 3, 1)
    V = (np.asarray(centri)[:, None, :] + v0[None] * raggi[:, None, :]).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * len(v0) + f0[None]).reshape(-1, 3); return V, F, len(v0), v0

class Pezzi:
    """Raccoglie maglie piccole e le versa nella raccolta per materiale."""
    def __init__(self): self.d = {}
    def add(self, mat, V, F, C):
        L = self.d.setdefault(mat, [[], [], [], 0]); L[0].append(np.asarray(V, float)); L[1].append(np.asarray(F, int) + L[3]); L[2].append(np.asarray(C, float)); L[3] += len(V)
    def versa(self, racc, T):
        for m, (V, F, C, _) in self.d.items():
            if V: racc.aggiungi(m, T(np.vstack(V)), np.vstack(F), np.vstack(C))

def _stelo(pz, a, b, w, col, mat="steli"):
    """Stelo sottile: due nastri incrociati (si vede da ogni lato con pochi triangoli)."""
    d = _norm(b - a); e1 = _norm(np.cross(d, [0.3, 0.7, 0.1])); e2 = np.cross(d, e1); m = (a + b) / 2 + e1 * np.linalg.norm(b - a) * 0.04
    for e in (e1, e2):
        V = np.array([a - e * w, a + e * w, m - e * w * 0.8, m + e * w * 0.8, b - e * w * 0.5, b + e * w * 0.5])
        pz.add(mat, V, [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)], np.tile(col, (6, 1)) * np.array([[0.7], [0.7], [0.85], [0.85], [1], [1]]))

def _fiore(pz, p, tipo, FI, rng):
    """Fiore in 3D sulla cima p: capolino a raggi (margherita, camomilla, tarassaco, fiordaliso), coppa a petali (ranuncolo,
    papavero col centro scuro), testa a palla (trifoglio, soffione, boccio)."""
    d = FI["d_m"] * rng.uniform(0.8, 1.2); nr = _norm(np.r_[rng.normal(0, 0.35, 2), 1.0])
    if tipo == "boccio": nr = _norm(np.r_[rng.normal(0, 1, 2), -0.6])             # boccio di papavero chino
    x = _norm(np.cross(nr, [0.2, 0.9, 0.1])); y = np.cross(nr, x)
    if "raggi" in FI:
        nrag = 24 if tipo != "tarassaco" else 40; V = [p + nr * d * 0.06]; C = [np.array(FI.get("disco", FI["raggi"]))]; F = []
        for k in range(nrag):
            a = k / nrag * 2 * np.pi + rng.normal(0, 0.05); u = x * np.cos(a) + y * np.sin(a); w = (0.11 if tipo != "fiordaliso" else 0.3) * d
            L = d / 2 * rng.uniform(0.85, 1.1); r0 = d * (0.18 if "disco" in FI else 0.05)
            base = p + u * r0; tip = p + u * (r0 + L) - nr * L * (0.15 if tipo != "fiordaliso" else -0.1)
            perp = np.cross(nr, u) * w; i = len(V)
            V += [base - perp * 0.6, base + perp * 0.6, tip + perp, tip - perp]; C += [np.array(FI["raggi"]) * 0.85] * 2 + [np.array(FI["raggi"])] * 2
            F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
        pz.add("fiori", np.array(V), F, np.array(C))
        if "disco" in FI:
            Vd, Fd, _, _ = _sfera((p + nr * d * 0.04)[None], np.array([[d * 0.2, d * 0.2, d * 0.1]]), 1); pz.add("fiori", Vd, Fd, np.tile(FI["disco"], (len(Vd), 1)))
    elif "petali" in FI:
        n = FI["n"]; V, F, C = [], [], []
        for k in range(n):
            a = k / n * 2 * np.pi + rng.normal(0, 0.1); u = x * np.cos(a) + y * np.sin(a); v_ = np.cross(nr, u); i = len(V)
            pts = [p]
            for t, w in ((0.35, 0.55), (0.7, 0.75), (1.0, 0.55)): pts += [p + u * d / 2 * t + nr * d * 0.25 * t * t - v_ * d / 2 * w, p + u * d / 2 * t + nr * d * 0.25 * t * t + v_ * d / 2 * w]
            V += pts; c = np.array(FI["petali"]) * rng.uniform(0.9, 1.05); C += [c * 0.8] + [c] * 6
            F += [(i, i + 1, i + 2), (i + 1, i + 3, i + 4), (i + 1, i + 4, i + 2), (i + 3, i + 5, i + 6), (i + 3, i + 6, i + 4)]
        pz.add("fiori", np.array(V), F, np.array(C))
        Vd, Fd, _, _ = _sfera((p + nr * d * 0.06)[None], np.array([[d * 0.12, d * 0.12, d * 0.12]]), 1)
        pz.add("fiori", Vd, Fd, np.tile(FI.get("centro", [0.9, 0.75, 0.2]), (len(Vd), 1)))
    else:
        r = d / 2; Vd, Fd, _, _ = _sfera(p[None], np.array([[r, r, r * (1.3 if tipo == "boccio" else 1.0)]]), 2 if tipo == "soffione" else 1)
        pz.add("fiori", Vd, Fd, np.tile(FI["testa"], (len(Vd), 1)) * rng.uniform(0.92, 1.05))

# ------------------------------------------------------------------------------------------------ pezzo
def crea(R, s, racc, ox=0.0, oy=0.0, lato=None, ground=True, rot_z=0.0):
    D = R.dati; rg = R.caso("misure"); rng = R.caso("forma"); TP = D["tipi"][s["tipo"]]; col = D["colori"]
    mis = {}
    c_, s_ = np.cos(rot_z), np.sin(rot_z); M = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
    T = lambda V: np.asarray(V, float) @ M.T + [ox, oy, 0]
    Lx = float(lato[0]) if lato else rg.uniform(*D["lato_m"]); Ly = float(lato[1]) if lato else Lx
    mis["lato_m"] = [round(Lx, 2), round(Ly, 2)]
    stg = s["stagione"]; ftg = np.array(col["stagione"][stg])
    pal = [np.clip(np.array(c) * ftg, 0, 1) for c in col[s["colore"]]]
    if stg == "inverno": pal = [np.clip(np.array(col["secco_inverno"]) * f + np.array(c) * 0.25, 0, 1) for c, f in zip(col[s["colore"]], (0.75, 0.85, 0.7))]
    # ---- terreno: griglia con rilievo, sentiero, solchi, pozzanghere, cumuli di talpa
    TR = D["terreno"]; dp = TR["passo_m"] * PASSO_SCALA; nx, ny = int(Lx / dp) + 1, int(Ly / dp) + 1
    X, Y = np.meshgrid(np.linspace(-Lx / 2, Lx / 2, nx), np.linspace(-Ly / 2, Ly / 2, ny), indexing="ij")
    import muro as MU
    Z = TR["rilievo_m"] * (_n01(X.shape, max(2, int(nx / 3)), int(rg.integers(1e6))) - 0.5) + 0.005 * (_n01(X.shape, max(2, int(nx / 20)), int(rg.integers(1e6))) - 0.5)   # ondulazione larga (~1 m) + grumi fini
    yc = None
    nudo = np.zeros_like(X)                                          # 1 = terra nuda (non ci cresce niente)
    umido = np.zeros_like(X); conche = np.zeros_like(X)              # conche = dove l'acqua può ristagnare (fondo dei solchi, pozzanghera)
    if s["posto"] in ("bordo_strada", "aia_e_cortile") or s["tipo"] == "erba_calpestata_a_chiazze":
        if s["posto"] == "aia_e_cortile":                                # aia: grandi chiazze di terra battuta
            m = _n01(X.shape, max(2, int(nx / 12)), int(rg.integers(1e6))); nudo = np.clip((m - 0.42) / 0.12, 0, 1)
            mis["aia"] = "terra battuta a chiazze"
        else:                                                            # sentiero o strada lungo x, serpeggiante (coerenza calpestio)
            yc = Ly * rg.uniform(-0.15, 0.15) + Ly * 0.08 * np.sin(X / Lx * np.pi * rg.uniform(0.8, 1.6) + rg.uniform(0, 6))
            w = rg.uniform(*D["segni"]["solchi_di_ruote"]["scartamento_m"]) / 2 + 0.35 if "solchi_di_ruote" in s["segni"] else rg.uniform(0.2, 0.35)
            dd = np.abs(Y - yc); nudo = np.clip((w + 0.15 - dd) / 0.3, 0, 1) * (0.75 + 0.25 * _n01(X.shape, max(2, int(nx / 8)), 5))
            Z -= 0.02 * nudo; mis["sentiero_largo_m"] = round(float(2 * w), 2)
            if "solchi_di_ruote" in s["segni"]:
                SR = D["segni"]["solchi_di_ruote"]; sc = rg.uniform(*SR["scartamento_m"]) / 2; lw = rg.uniform(*SR["largo_m"]); fd = rg.uniform(*SR["fondo_m"])
                for sg in (-1, 1):
                    q = np.abs(Y - (yc + sg * sc)); prof = np.clip(1 - (q / lw) ** 2, 0, 1); Z -= fd * prof * (0.7 + 0.3 * _n01(X.shape, max(2, int(nx / 10)), 8 + sg))
                    Z += 0.015 * np.exp(-((q - lw * 1.2) / (lw * 0.5)) ** 2)            # cordolo di fango spinto ai lati
                    umido = np.maximum(umido, prof); conche = np.maximum(conche, (prof > 0.55) * (_n01(X.shape, max(2, int(nx / 6)), 13 + sg) > 0.55))   # acqua a tratti nel fondo
                mis["solchi"] = {"scartamento_m": round(2 * sc, 2), "fondo_m": round(fd, 3)}
    if "pozzanghera" in s["segni"]:
        rp = rg.uniform(*D["segni"]["pozzanghera"]["raggio_m"]); cx = rg.uniform(-Lx * 0.25, Lx * 0.25)
        cy = float(yc[int((cx + Lx / 2) / dp), 0]) if yc is not None else rg.uniform(-Ly * 0.25, Ly * 0.25)     # sulla strada, se c'è
        q = np.sqrt(((X - cx) / rp) ** 2 + ((Y - cy) / (rp * 0.6)) ** 2) * (0.85 + 0.3 * _n01(X.shape, max(2, int(nx / 10)), 11))
        conca = np.clip(1 - q, 0, 1); Z -= 0.06 * conca ** 0.7; conche = np.maximum(conche, conca > 0.12); nudo = np.maximum(nudo, np.clip((1.25 - q) / 0.3, 0, 1)); umido = np.maximum(umido, np.clip((1.5 - q) / 0.6, 0, 1))
        mis["pozzanghera_m"] = round(2 * rp, 2)
    talpe = []
    if "cumuli_di_talpa" in s["segni"]:
        ST = D["segni"]["cumuli_di_talpa"]
        for _ in range(int(rg.integers(*ST["n"]))):
            cx, cy = rg.uniform(-Lx * 0.4, Lx * 0.4), rg.uniform(-Ly * 0.4, Ly * 0.4); r = rg.uniform(*ST["raggio_m"]); h = rg.uniform(*ST["alto_m"])
            q = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / r * (0.9 + 0.2 * _n01(X.shape, max(2, int(nx / 3)), int(rg.integers(1e6))))
            Z += h * np.clip(1 - q * q, 0, 1) ** 0.8 + 0.008 * np.clip(1 - q, 0, 1) * (_n01(X.shape, max(2, int(nx / 1.5)), 3) - 0.5)
            nudo = np.maximum(nudo, np.clip((1.1 - q) / 0.2, 0, 1)); talpe.append((cx, cy, r))
        mis["cumuli_di_talpa"] = len(talpe)
    Z = Z - np.percentile(Z, 2) + 0.004                               # la zolla sta sopra il piano della scena (le conche arrivano a 0)
    muro_y = None
    if s["posto"] == "piede_dei_muri":                              # muro a nord: il prato finisce contro il muro
        muro_y = Ly / 2 - 0.05; umido = np.maximum(umido, np.clip(1 - (muro_y - Y) / 0.35, 0, 1) * 0.6)
    # tinte del terreno: terra asciutta, bagnata dove ristagna, verde dove c'è la cotica
    copertura = rg.uniform(*TP["copertura"]) * (1 - nudo)
    terra = np.array(TR["terra"]) * (0.85 + 0.3 * _n01(X.shape, max(2, int(nx / 4)), 21))[..., None]
    terra = terra * (1 - umido[..., None] * 0.45) + np.array(TR["terra_bagnata"]) * umido[..., None] * 0.45
    for (cx, cy, r) in talpe:
        q = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / r; terra = np.where((q < 1.05)[..., None], np.array(col["talpa"]) * (0.85 + 0.3 * _n01(X.shape, max(2, int(nx / 30)), 4))[..., None], terra)
    verde = pal[1] * 0.55 * (0.8 + 0.4 * _n01(X.shape, max(2, int(nx / 6)), 22))[..., None]
    Cg = terra * (1 - copertura[..., None]) + verde * copertura[..., None]
    if ground:
        idx = np.arange(nx * ny).reshape(nx, ny); q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        Pg = np.stack([X, Y, Z + 0.004], -1).reshape(-1, 3)
        racc.aggiungi("terra", T(Pg), np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], np.clip(Cg.reshape(-1, 3), 0, 1))
        if "pozzanghera" in s["segni"] or "solchi_di_ruote" in s["segni"]:   # acqua ferma nelle conche: un velo piano al livello del bordo basso
            # acqua: piani orizzontali che tagliano il terreno (il terreno sopra il pelo la nasconde, la riva viene da sé)
            piani = []
            if "pozzanghera" in s["segni"]:
                inp = (conche > 0); zz = Z[inp]
                if inp.any(): piani.append((X[inp].min() - 0.1, X[inp].max() + 0.1, Y[inp].min() - 0.1, Y[inp].max() + 0.1, np.percentile(zz, 70)))
            if "solchi_di_ruote" in s["segni"] and yc is not None:
                for sg in (-1, 1):
                    for _ in range(int(rg.integers(1, 3))):
                        x0 = rg.uniform(-Lx * 0.4, Lx * 0.3); x1 = min(x0 + rg.uniform(0.4, 1.1), Lx / 2 - 0.05); i0, i1 = int((x0 + Lx / 2) / dp), int((x1 + Lx / 2) / dp)
                        yy = float(np.mean(yc[i0:i1, 0])) + sg * mis["solchi"]["scartamento_m"] / 2
                        band = (X >= x0) & (X <= x1) & (np.abs(Y - yy) < 0.1)
                        if band.any(): piani.append((x0, x1, yy - 0.12, yy + 0.12, float(np.percentile(Z[band], 25)) + 0.012))
            for (xa, xb, ya, yb, lv) in piani:
                xa, xb, ya, yb = max(xa, -Lx / 2 + 0.02), min(xb, Lx / 2 - 0.02), max(ya, -Ly / 2 + 0.02), min(yb, Ly / 2 - 0.02)
                copertura[(X >= xa) & (X <= xb) & (Y >= ya) & (Y <= yb) & (Z < lv + 0.006)] = 0      # niente erba sott'acqua
                Va = np.array([[xa, ya, lv], [xb, ya, lv], [xb, yb, lv], [xa, yb, lv]]); racc.aggiungi("acqua", T(Va), np.array([[0, 1, 2], [0, 2, 3]]), np.tile(col["acqua"], (4, 1)))
            mis["specchi_d_acqua"] = len(piani)
    zq = lambda x, y: Z[np.clip(((x + Lx / 2) / dp).astype(int), 0, nx - 1), np.clip(((y + Ly / 2) / dp).astype(int), 0, ny - 1)]
    cop_q = lambda x, y: copertura[np.clip(((x + Lx / 2) / dp).astype(int), 0, nx - 1), np.clip(((y + Ly / 2) / dp).astype(int), 0, ny - 1)]
    # ---- carte d'erba
    secco = 0.6 if s["colore"] == "giallo_secco" else (0.9 if stg == "inverno" else 0.15)
    tipo_t = "stoppia" if s["tipo"] == "prato_falciato" else "fili"
    tela = tela_erba(R.caso("tela_erba"), tipo_t, pal, spighe=TP.get("spighe", 0.0) if stg != "inverno" else 0.0, secco=secco)
    mat = "fogliame:erba:" + s["tipo"]; racc.tele[mat] = tela
    area = Lx * Ly; nc = int(area * TP["carte_m2"] * CARTE_SCALA); P = np.c_[rng.uniform(-Lx / 2, Lx / 2, nc * 2), rng.uniform(-Ly / 2, Ly / 2, nc * 2)]
    P = P[rng.random(len(P)) < cop_q(P[:, 0], P[:, 1])][:nc]
    if muro_y is not None: P = P[P[:, 1] < muro_y - 0.04]
    h = rng.uniform(*TP["alto_m"], len(P))
    if s["tipo"] == "erbacce_ai_muri" and muro_y is not None:             # più alte verso il muro
        fascia = rg.uniform(*TP["fascia_muro_m"]); h *= 1 + 1.4 * np.clip(1 - (muro_y - P[:, 1]) / fascia, 0, 1)
    if stg == "inverno": h *= 0.6                                       # erba d'inverno schiacciata
    rif = []
    if "sterco" in s["segni"]:                                          # ciuffi rifiutati attorno allo sterco (il bestiame non bruca lì)
        SS = D["segni"]["sterco"]
        for _ in range(int(rg.integers(*SS["n"]))): rif.append((rg.uniform(-Lx * 0.35, Lx * 0.35), rg.uniform(-Ly * 0.35, Ly * 0.35), rg.uniform(*SS["raggio_m"])))
        for (cx, cy, r) in rif:
            dd = np.hypot(P[:, 0] - cx, P[:, 1] - cy); h = np.where(dd < r * 4, h * np.clip(5 - dd / r, 1, 4), h)
    piega = 0.45 if stg == "inverno" else 0.15
    basi, assi, nrm, lun = [], [], [], []
    for k in range(len(P)):
        z0 = zq(P[k:k + 1, 0], P[k:k + 1, 1])[0]; a = rng.uniform(0, np.pi); lean = _norm(np.r_[rng.normal(0, piega, 2), 1.0])
        for da in (0.0, np.pi / 2):                                     # due carte incrociate per ciuffo
            nn = np.array([np.cos(a + da), np.sin(a + da), 0.0])
            basi.append([P[k, 0] - np.cross(lean, nn)[0] * 0, P[k, 1], z0]); assi.append(lean); nrm.append(nn); lun.append(h[k])
    if basi:
        basi = np.array(basi); lun = np.array(lun)
        Vc, Fc, UVc = vg.carte(basi, np.array(assi), np.array(nrm), lun, np.full(len(basi), 1.15), rng.integers(0, 16, len(basi)), n=4, piega=0.05)
        tinta = np.repeat(rng.uniform(0.85, 1.12, len(basi)), 6)[:, None] * np.ones(3); tinta[np.arange(len(Vc)) % 3 == 0] *= 0.8
        racc.aggiungi(mat, T(Vc), Fc, tinta, UVc)
    mis["ciuffi_d_erba"] = int(len(P))
    if s["tipo"] == "prato_falciato":                                   # andane di fieno: carte distese a mucchi lunghi
        tf = tela_erba(R.caso("tela_fieno"), "fieno", [col["fieno"]]); mf = "fogliame:fieno"; racc.tele[mf] = tf
        b_, a_, n_, l_ = [], [], [], []
        for j in range(int(rg.integers(*TP["andane"]))):
            y0 = rg.uniform(-Ly * 0.3, Ly * 0.3); larg = rg.uniform(0.6, 1.0)
            for _ in range(int(Lx * larg * 260)):
                x = rg.uniform(-Lx / 2, Lx / 2); y = y0 + rng.normal(0, larg * 0.28); zz = zq(np.array([x]), np.array([y]))[0] + 0.12 * np.exp(-((y - y0) / (larg * 0.35)) ** 2) * rng.uniform(0.2, 1)
                ax = _norm(np.r_[np.cos(rng.uniform(0, 6.28)), np.sin(rng.uniform(0, 6.28)), rng.normal(0, 0.25)]); b_.append([x, y, zz]); a_.append(ax); n_.append(_norm(np.r_[rng.normal(0, 0.3, 2), 1.0])); l_.append(rng.uniform(0.15, 0.3))
        Vf, Ff, UVf = vg.carte(np.array(b_), np.array(a_), np.array(n_), np.array(l_), np.full(len(b_), 0.8), rng.integers(0, 16, len(b_)), n=4, piega=0.1)
        racc.aggiungi(mf, T(Vf), Ff, np.ones((len(Vf), 3)) * rng.uniform(0.85, 1.05), UVf); mis["andane"] = j + 1
    if "trifoglio" in D["piante"][s["piante"]] and stg != "inverno":   # chiazze di trifoglio fra l'erba
        tt = tela_erba(R.caso("tela_trifoglio"), "trifoglio", pal); mt = "fogliame:trifoglio"; racc.tele[mt] = tt
        m = _n01(X.shape, max(2, int(nx / 8)), 31) * copertura; frac = D["piante"][s["piante"]]["trifoglio"]
        pts = np.c_[rng.uniform(-Lx / 2, Lx / 2, int(area * 120)), rng.uniform(-Ly / 2, Ly / 2, int(area * 120))]
        ii = np.clip(((pts[:, 0] + Lx / 2) / dp).astype(int), 0, nx - 1); jj = np.clip(((pts[:, 1] + Ly / 2) / dp).astype(int), 0, ny - 1)
        pts = pts[m[ii, jj] > 1 - frac * 1.4]
        if len(pts):
            z0 = zq(pts[:, 0], pts[:, 1]); a = rng.uniform(0, np.pi, len(pts)); nn = np.c_[np.cos(a), np.sin(a), np.zeros(len(pts))]
            Vt, Ft, UVt = vg.carte(np.c_[pts, z0], np.tile([0, 0, 1.0], (len(pts), 1)), nn, rng.uniform(0.06, 0.12, len(pts)), np.full(len(pts), 1.0), rng.integers(0, 16, len(pts)), n=4, piega=0.3)
            racc.aggiungi(mt, T(Vt), Ft, np.ones((len(Vt), 3)), UVt); mis["chiazze_trifoglio"] = int(len(pts))
    # ---- piante alte (ortiche, cardi, pannocchie del romice) a gruppi
    PI = D["piante"][s["piante"]]
    for nome, dens in PI.get("alte", {}).items():
        tp = tela_erba(R.caso("tela_" + nome), nome if nome != "romice" else "pannocchia", pal if nome != "cardo" else [np.array(c) * 0.85 for c in pal])
        ma = "fogliame:" + nome; racc.tele[ma] = tp
        ng = max(1, int(area * dens / 6)); b_, a_, n_, l_ = [], [], [], []
        for g in range(ng):
            if muro_y is not None and rng.random() < 0.7: gc = np.array([rg.uniform(-Lx * 0.45, Lx * 0.45), muro_y - rg.uniform(0.15, 0.6)])
            else: gc = np.array([rg.uniform(-Lx * 0.45, Lx * 0.45), rg.uniform(-Ly * 0.45, Ly * 0.4)])
            for _ in range(int(rng.integers(4, 12))):
                p = gc + rng.normal(0, 0.25, 2)
                if cop_q(p[:1], p[1:])[0] < 0.2: continue
                hh = rng.uniform(0.6, 1.1) * (0.55 if stg == "inverno" else 1.0) * (1.3 if nome == "cardo" else 1.0)
                for da in (0, np.pi / 2):
                    a = rng.uniform(0, np.pi) + da; b_.append([p[0], p[1], zq(p[:1], p[1:])[0]]); a_.append(_norm(np.r_[rng.normal(0, 0.08, 2), 1])); n_.append([np.cos(a), np.sin(a), 0]); l_.append(hh)
        if b_:
            b_ = np.array(b_); l_ = np.array(l_); a_ = np.array(a_); n_ = np.array(n_)
            Va, Fa, UVa = vg.carte(b_, a_, n_, l_, np.full(len(b_), 0.7), rng.integers(0, 16, len(b_)), n=4, piega=0.05)
            ct = np.ones((len(Va), 3)) * (np.array([0.75, 0.7, 0.55]) if stg == "inverno" else 1.0)
            racc.aggiungi(ma, T(Va), Fa, ct, UVa); mis["piante_alte:" + nome] = int(len(b_) / 2)
    # ---- rosette in 3D (piantaggine, tarassaco, margherita, romice, bardana)
    pz = Pezzi(); SG = {**_sagome_albero(), **D["sagome"]}
    for nome, dens in PI.get("rosette", {}).items():
        RS = D["rosette"][nome]; n_r = int(area * dens * (0.5 if stg == "inverno" else 1.0))
        cs = np.array(RS["colore"]) * (np.array([1.2, 0.95, 0.7]) if stg == "inverno" else ftg)
        for _ in range(n_r):
            p = np.array([rng.uniform(-Lx / 2, Lx / 2), rng.uniform(-Ly / 2, Ly / 2)])
            if cop_q(p[:1], p[1:])[0] < 0.25 and nome not in ("piantaggine_maggiore",): continue     # la piantaggine maggiore regge il calpestio
            if muro_y is not None and p[1] > muro_y - 0.05: continue
            z0 = zq(p[:1], p[1:])[0] + 0.006; nf = int(rng.integers(*RS["foglie"])); a0 = rng.uniform(0, 6.28); L = rng.uniform(*RS["lung_m"])
            if nome in ("romice", "bardana"): L *= 1.0 if stg != "inverno" else 0.6
            ang = a0 + np.arange(nf) * 2.4; Lf = L * rng.uniform(0.7, 1.1, nf)
            alza = {"romice": 0.55, "bardana": 0.35, "tarassaco": 0.12, "piantaggine_lanciuola": 0.3}.get(nome, 0.06)
            ax = _norm(np.c_[np.cos(ang), np.sin(ang), np.full(nf, alza) + rng.normal(0, 0.05, nf)]); nn = _norm(np.c_[-ax[:, 0] * ax[:, 2], -ax[:, 1] * ax[:, 2], np.ones(nf)])
            cc = np.tile(cs, (nf, 1)) * rng.uniform(0.8, 1.15, (nf, 1))
            V, F, C = vg.foglie(np.tile([p[0], p[1], z0], (nf, 1)), nn, ax, Lf, SG[RS["sagoma"]], 0.12 if nome != "bardana" else 0.2, cc, rng)
            pz.add("foglie", V, F, C)
            top = np.array([p[0], p[1], z0])
            if nome == "piantaggine_maggiore" and stg in ("estate", "autunno"):
                for _ in range(int(rng.integers(*RS["spighe"]))):
                    hh = rng.uniform(*RS["spiga_m"]); b = top + _norm(np.r_[rng.normal(0, 0.25, 2), 1]) * hh
                    _stelo(pz, top, b, 0.002, np.array([0.35, 0.4, 0.2])); Vs, Fs, _, _ = _sfera(((top + b) / 2 + (b - top) * 0.25)[None], np.array([[0.0035, 0.0035, hh * 0.28]]), 1); pz.add("fiori", Vs, Fs, np.tile([0.42, 0.42, 0.25], (len(Vs), 1)))
            if nome == "piantaggine_lanciuola" and stg != "inverno":
                for _ in range(int(rng.integers(*RS["testine"]))):
                    hh = rng.uniform(*RS["spiga_m"]); b = top + _norm(np.r_[rng.normal(0, 0.2, 2), 1]) * hh
                    _stelo(pz, top, b, 0.0015, np.array([0.35, 0.42, 0.2])); Vs, Fs, _, _ = _sfera(b[None], np.array([[0.005, 0.005, 0.012]]), 1); pz.add("fiori", Vs, Fs, np.tile([0.22, 0.17, 0.12], (len(Vs), 1)))
                    Vr, Fr, _, _ = _sfera((b - [0, 0, 0.004])[None], np.array([[0.008, 0.008, 0.003]]), 1); pz.add("fiori", Vr, Fr, np.tile([0.92, 0.9, 0.8], (len(Vr), 1)))
            if nome == "romice" and stg != "primavera":
                hh = rng.uniform(*RS["pannocchia_m"]) * (0.8 if stg == "inverno" else 1); b = top + _norm(np.r_[rng.normal(0, 0.1, 2), 1]) * hh
                _stelo(pz, top, b, 0.004, np.array([0.5, 0.28, 0.16]))
                for j in range(int(rng.integers(6, 12))):
                    q0 = top + (b - top) * rng.uniform(0.45, 1.0); q1 = q0 + _norm(np.r_[rng.normal(0, 1, 2), 1.2]) * rng.uniform(0.05, 0.14)
                    _stelo(pz, q0, q1, 0.0015, np.array([0.5, 0.28, 0.16]))
                    Vs, Fs, _, _ = _sfera(np.linspace(q0, q1, 6) + rng.normal(0, 0.004, (6, 3)), np.full((6, 3), 0.005), 0); pz.add("fiori", Vs, Fs, np.tile(np.array([0.5, 0.26, 0.13]) * rng.uniform(0.8, 1.2), (len(Vs), 1)))
        mis["rosette:" + nome] = n_r
    # ---- fiori in 3D sugli steli
    FS = D["fiori"][s["fiori"]]; nfi = 0
    if FS["tipi"]:
        nomi = list(FS["tipi"]); pw = np.array([FS["tipi"][k] for k in nomi]); pw = pw / pw.sum()
        m = _n01(X.shape, max(2, int(nx / 10)), 41)                     # i fiori fanno macchie, non coriandoli
        for _ in range(int(area * FS["per_m2"] * 2 * FIORI_SCALA)):
            p = np.array([rng.uniform(-Lx / 2, Lx / 2), rng.uniform(-Ly / 2, Ly / 2)])
            i_, j_ = int((p[0] + Lx / 2) / dp), int((p[1] + Ly / 2) / dp)
            if rng.random() > m[min(i_, nx - 1), min(j_, ny - 1)] * copertura[min(i_, nx - 1), min(j_, ny - 1)] * 1.3 or (muro_y is not None and p[1] > muro_y - 0.05): continue
            tipo = nomi[int(rng.choice(len(nomi), p=pw))]; FI = D["fiore"][tipo]
            hmax = TP["alto_m"][1] * (1.1 if tipo in ("papavero", "fiordaliso", "ranuncolo", "camomilla", "soffione", "boccio") else 0.9)
            hh = float(np.clip(rng.uniform(*FI["stelo_m"]), 0.03, max(0.05, hmax * 1.2)))
            base = np.array([p[0], p[1], zq(p[:1], p[1:])[0]]); top = base + _norm(np.r_[rng.normal(0, 0.12, 2), 1]) * hh
            if tipo == "boccio": top = top + [0.02, 0, -0.02]
            _stelo(pz, base, top, 0.0013, pal[0] * 0.8); _fiore(pz, top, tipo, FI, rng); nfi += 1
            if nfi >= int(area * FS["per_m2"] * FIORI_SCALA): break
    mis["fiori"] = nfi
    # ---- segni: sterco, sassi, foglie cadute
    if rif:
        for (cx, cy, r) in rif:
            ang = np.linspace(0, 2 * np.pi, 28, endpoint=False); V, F, C = [], [], []
            z0 = zq(np.array([cx]), np.array([cy]))[0]; V.append([cx, cy, z0 + 0.035]); C.append(np.array(col["sterco"]) * 1.15)
            for ring, (rr_, zz) in enumerate(((0.35, 0.03), (0.7, 0.022), (1.0, 0.006))):
                for a in ang: w = r * rr_ * (1 + 0.12 * np.sin(3 * a + cx * 7)); V.append([cx + np.cos(a) * w, cy + np.sin(a) * w * 0.85, z0 + zz]); C.append(np.array(col["sterco"]) * (1.15 - 0.1 * ring + (0.25 if ring == 1 else 0)))
            n = len(ang)
            for i in range(n): F.append((0, 1 + i, 1 + (i + 1) % n))
            for ring in range(2):
                for i in range(n):
                    a0 = 1 + ring * n + i; a1 = 1 + ring * n + (i + 1) % n; F += [(a0, a0 + n, a1 + n), (a0, a1 + n, a1)]
            pz.add("terra", np.array(V), F, np.array(C))
        mis["sterco"] = len(rif)
    if "sassi_affioranti" in s["segni"]:
        SA = D["segni"]["sassi_affioranti"]; ns = int(rg.integers(*SA["n"]))
        for _ in range(ns):
            c0 = np.array([rg.uniform(-Lx * 0.45, Lx * 0.45), rg.uniform(-Ly * 0.45, Ly * 0.45), 0.0]); L = rg.uniform(*SA["lung_m"])
            rs = np.array([L / 2, L / 2 * rg.uniform(0.5, 0.85), L * rg.uniform(0.18, 0.3)]); c0[2] = zq(c0[:1], c0[1:2])[0] - rs[2] * rg.uniform(0.2, 0.5)
            V, F, _, v0 = _sfera(c0[None], rs[None], 2); V = c0 + np.sign(V - c0) * np.abs((V - c0) / rs) ** 0.6 * rs
            a = rg.uniform(0, 6.28); Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); V = (V - c0) @ Rz.T + c0
            V += rng.normal(0, L * 0.012, V.shape)
            up = np.clip((V[:, 2] - c0[2]) / rs[2], 0, 1)
            C = np.array(col["sasso"]) * rg.uniform(0.75, 1.05) * (0.85 + 0.2 * up)[:, None]
            lich = (rng.random(len(V)) < 0.15) & (up > 0.5); C[lich] = np.array(col["lichene"])
            pz.add("sassi", V, F, C)
        mis["sassi"] = ns
    if "foglie_cadute" in s["segni"]:
        FC = D["segni"]["foglie_cadute"]; nfo = int(area * rg.uniform(*FC["per_m2"]))
        cen = np.c_[rng.uniform(-Lx / 2, Lx / 2, nfo * 2), rng.uniform(-Ly / 2, Ly / 2, nfo * 2)]
        m = _n01(X.shape, max(2, int(nx / 8)), 51); ii = np.clip(((cen[:, 0] + Lx / 2) / dp).astype(int), 0, nx - 1); jj = np.clip(((cen[:, 1] + Ly / 2) / dp).astype(int), 0, ny - 1)
        w_ = m[ii, jj] + (0.4 * np.clip(1 - (muro_y - cen[:, 1]) / 0.6, 0, 1) if muro_y is not None else 0)   # il vento le ammucchia al muro
        cen = cen[rng.random(len(cen)) < w_][:nfo]
        z0 = zq(cen[:, 0], cen[:, 1]) + 0.01 + rng.uniform(0, 0.03, len(cen))
        ax = _norm(np.c_[rng.normal(0, 1, (len(cen), 2)), rng.normal(0, 0.15, len(cen))]); nn = _norm(np.c_[rng.normal(0, 0.3, (len(cen), 2)), np.ones(len(cen))])
        cc = np.array(col["foglie"])[rng.integers(0, 4, len(cen))] * rng.uniform(0.8, 1.15, (len(cen), 1)) * (0.7 if stg == "inverno" else 1.0)
        sg = SG["lobata"] if rng.random() < 0.5 else SG["ovale"]
        V, F, C = vg.foglie(np.c_[cen, z0], nn, ax, rng.uniform(0.05, 0.11, len(cen)), sg, 0.25, cc, rng); pz.add("foglie_secche", V, F, C); mis["foglie_cadute"] = int(len(cen))
    pz.versa(racc, T)
    # ---- muro a nord (piede dei muri): faccia di muro.py con la malta
    if muro_y is not None and ground:
        pi = json.load(open(os.path.join(QUI, "..", "regole", "materiali", col["muro_pietra"]))); Hw = 1.0
        PM = {"concio_h": rg.uniform(0.16, 0.26), "concio_w_su_h": rg.uniform(1.3, 2.0), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": pi}
        U, Vv, dep, cm = MU.faccia(Lx, Hw, int(rg.integers(1e6)), PM, du=0.01, umido=0.35)
        from scipy.ndimage import gaussian_filter as _gf
        dep = _gf(dep, 0.8); cm = np.clip(cm, 0, 1) ** (1 / 2.2); nu, nv = U.shape; idx = np.arange(nu * nv).reshape(nu, nv)
        Pm = np.stack([U - Lx / 2, np.full(U.shape, muro_y + 0.02) - dep, Vv - 0.05], -1).reshape(-1, 3)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        racc.aggiungi("sassi", T(Pm), np.r_[q[:, [0, 2, 1]], q[:, [0, 3, 2]]], cm.reshape(-1, 3)); mis["muro"] = f"pietra, alto {Hw:.1f} m a nord"
    return mis

def _n01(shape, cella, seme):
    """Rumore a valori fra 0 e 1 (media 0,5). muro.vrum dà media 0 e scarto 1: preso per 0-1 dava macchie nere e soglie sbagliate."""
    import muro as MU
    return np.clip(0.5 + 0.18 * MU.vrum(shape, int(cella), int(seme) % (2 ** 31)), 0, 1)

_SAG = None
def _sagome_albero():
    global _SAG
    if _SAG is None: _SAG = json.load(open(os.path.join(QUI, "..", "regole", "albero.json"), encoding="utf-8"))["sagome_foglie"]
    return _SAG

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k] if s[k] != [] else "niente", "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(posizione=(0.0, 0.0), lato=(4.0, 4.0), seme=1, scelte=None, stagione=None, racc=None, terreno=True, rot_z=0.0, contesto=None):
    """Per le scene: una zolla di prato lato[0] × lato[1] m nella raccolta racc. stagione: primavera/estate/autunno/inverno.
    terreno=False non fa la terra (l'erba si posa a quota 0 sul terreno della scena) né il muro. Ritorna (racc, scelte, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "manto_erboso.json"), encoding="utf-8"))
    sc = dict(scelte or {})
    if stagione: sc["stagione"] = stagione
    s = scegli(R, sv, {k: v for k, v in sc.items() if k in R.dati["variabili"]["gruppi"]}, contesto or {})
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), lato=lato, ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "manto_erboso.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "prato.blend"))
    tutto = racc.vertici(); lo = tutto.min(0); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: (", ".join(v) if v else "niente").replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{mis['lato_m'][0]:.1f} × {mis['lato_m'][1]:.1f} m · {q(s['stagione'])} · {q(s['colore'])}",
             f"{q(s['tipo'])} · {q(s['piante'])} · {q(s['posto'])}",
             f"fiori: {q(s['fiori'])} · segni: {q(s['segni'])}"]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "prato.json"), "w"), indent=1, ensure_ascii=False)
    print("PRATO OK", [round(float(x), 2) for x in ing], s["tipo"], s["piante"], s["fiori"], s["segni"], s["posto"], s["colore"], s["stagione"], racc.triangoli(), "triangoli")
