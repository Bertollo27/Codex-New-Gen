# Forme delle sedute che non nascono dall'ossatura della sedia (gambe, sedile, schienale): ceppo, sgabello a tavole,
# sedute a X (sedia dantesca, faldistorio), sedute a cassa (sedia d'onore, cassapanca, banco con spalliera).
# La sceglie l'anello «forma» quando regole/sedia.json «forme_per_tipo» lo dice per il tipo estratto: la struttura
# minima della macrocategoria resta in forme/sedia.py, qui stanno solo le strutture che il tipo cambia del tutto.
# Le misure vengono dalle schede del tipo (studio O1223, Met: «alta», «W_su_H», «D_su_H», «lunga», «profonda»);
# dove la scheda non le dà si usano misure d'uso, dichiarate qui accanto.
# Lati: quelli della SEDUTA (di chi ci siede). La seduta guarda verso -Y: la sua sinistra è +X. Origine al centro, a terra.
import bpy, bmesh, math
import numpy as np
from legno import *
import legno

TIPO = (R.usate.get("tipo") or {}).get("id", "")
LU = R.lusso if R.lusso is not None else 0.5
VOX = 0.0028; VOXP = 0.0016
# variabili della scheda dello studio (seduta.json): finitura vale per tutte; sedile, stoffe e decoro dove la forma le sa portare
import finiture
SEDILE = R.scheda("sedile") or ""; STOFFE = R.scheda("stoffe") or "nessuna"
FINITURA = R.scheda("finitura") or "piallata"; DECORO = R.scheda("decoro") or "nessuno"
NOTE_VAR = {}
_FIN = finiture.applica_finitura(FINITURA, legno, R.caso("tinta"))
if _FIN: difetto("finitura", _FIN, "finitura (scheda delle variabili)")
SEDILE_PROPRIO = {"tipo.ceppo": "asse_unica", "tipo.sgabello-a-tavole": "asse_unica", "tipo.sedia-a-x": "cuoio_teso",
                  "tipo.faldistorio": "cuoio_teso", "tipo.sedia-d-onore": "coperchio_di_cassa", "tipo.cassapanca": "coperchio_di_cassa",
                  "tipo.panca-con-spalliera": "coperchio_di_cassa"}.get(TIPO)
if SEDILE and SEDILE != SEDILE_PROPRIO: NOTE_VAR["sedile"] = f"non si applica: il tipo ha il suo sedile ({SEDILE_PROPRIO.replace('_', ' ')})"
CON_CUSCINO = R.parte("cuscino") or STOFFE in ("cuscino_sciolto", "velluto_con_frange", "imbottitura_fissa_con_chiodi")
FRANGE = STOFFE == "velluto_con_frange"

def mis(nome, d):
    """Misura dalle schede se c'è, altrimenti misura d'uso (scritta nel registro come tale)."""
    if nome in R.dati["misure"] and R.dati["misure"][nome].get("campo"): return R.misura(nome)
    R.registro["misure"][nome] = round(d, 4); R.registro.setdefault("misure_d_uso", []).append(nome); return d

def ruota_x(P, ang):
    """Rotazione attorno a X (piano Y-Z)."""
    c, s = math.cos(ang), math.sin(ang); Q = P.copy()
    Q[:, 1] = P[:, 1] * c - P[:, 2] * s; Q[:, 2] = P[:, 1] * s + P[:, 2] * c; return Q

def asse_da_a(nome, a, b, sx, sy, curva=0.0, lati_tondi=False, asse=2, materia="legno", smusso=0.003, extra=None, spigoli=0.001):
    """Bastone dritto o appena curvo da a=(x,y,z) a b, sezione sx×sy (sx lungo X del mondo). Curva = freccia nel piano Y-Z."""
    a = np.array(a, float); b = np.array(b, float); v = b - a; L = float(np.linalg.norm(v)); n = 9
    an = [(L * k / (n - 1), sx, sy, 0.0, curva * math.sin(math.pi * k / (n - 1))) for k in range(n)]
    bm = tronco(an)
    ang = math.atan2(v[2], v[1]) - math.pi / 2          # porta Z locale lungo la direzione (piano Y-Z)
    def posa(P, a=a, ang=ang, dx=v[0], L=L):
        Q = ruota_x(P, ang); Q[:, 0] += a[0] + dx * (P[:, 2] / max(L, 1e-6)); Q[:, 1] += a[1]; Q[:, 2] += a[2]; return Q
    return pezzo(nome, bm, VOX, asse, posa=posa, smusso=smusso, materia=materia, extra=extra, spigoli=spigoli)

def scatola(nome, x0, x1, y0, y1, z0, z1, asse, locale=None, extra=None, smusso=0.002, materia="legno", voxel=VOX, spigoli=0.0012):
    """Tavola o blocco a spigoli vivi fra due angoli (coordinate del mondo)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if voxel == VOX and max(x1 - x0, y1 - y0, z1 - z0) > 0.8: voxel = 0.0042      # tavole lunghe: griglia più rada (peso per il banco)
    bm = tronco([(0, x1 - x0, y1 - y0, 0, 0), (z1 - z0, x1 - x0, y1 - y0, 0, 0)])
    def posa(P, cx=cx, cy=cy, z0=z0):
        P[:, 0] += cx; P[:, 1] += cy; P[:, 2] += z0; return P
    return pezzo(nome, bm, voxel, asse, posa=posa, locale=locale, extra=extra, smusso=smusso, materia=materia, spigoli=spigoli)

def riquadri(asse_u, n, L, H, faccia_y, verso, lusso, z0=0.0):
    """Specchiature a cornice in una tavola: la cornice resta a filo, dentro si scava (lusso basso) o si intaglia
    a pergamena (linenfold, lusso alto: la piega canonica dei pannelli XV-XVI sec.). asse_u: 0 = largo lungo X.
    Lavora sulle coordinate locali della tavola costruita con «scatola» (centrata in X/Y, Z da 0)."""
    cornice = 0.045 if L > 0.6 else 0.035
    def loc(P, N, asse_u=asse_u, n=n, L=L, H=H, faccia_y=faccia_y, verso=verso):
        u = P[:, asse_u] + L / 2; z = P[:, 2] - z0
        fronte = (P[:, 1] * verso > faccia_y - 0.0025)
        w = (L - cornice * (n + 1)) / n; k = np.clip(((u - cornice) // (w + cornice)).astype(int), 0, n - 1)
        uu = u - cornice - k * (w + cornice)                         # coordinata dentro la specchiatura
        dentro = (uu > 0) & (uu < w) & (z > cornice) & (z < H - cornice)
        bordo = np.minimum(np.minimum(uu, w - uu), np.minimum(z - cornice, H - cornice - z))
        prof = 0.006 * smooth(0.0, 0.006, bordo)
        if lusso >= 0.55:                                            # pergamena: pieghe verticali che si chiudono in cima e in fondo
            pieghe = 0.5 + 0.5 * np.cos(2 * math.pi * uu / max(w / 5, 0.012))
            chiude = smooth(0.0, 0.05, np.minimum(z - cornice, H - cornice - z))
            prof = prof * (0.35 + 0.65 * (1 - pieghe * chiude))
        P[:, 1] -= verso * prof * dentro * fronte
        return P
    def ext(P, N, c, asse_u=asse_u, L=L, H=H, faccia_y=faccia_y, verso=verso):
        u = P[:, asse_u] + L / 2; z = P[:, 2] - z0
        w = (L - cornice * (n + 1)) / n; k = np.clip(((u - cornice) // (w + cornice)).astype(int), 0, n - 1)
        uu = u - cornice - k * (w + cornice)
        bordo = np.minimum(np.minimum(uu, w - uu), np.minimum(z - cornice, H - cornice - z))
        ombra = smooth(0.004, 0.0, np.abs(bordo)) * (P[:, 1] * verso > faccia_y - 0.008)
        return mescola(c, ombra, COL["sporco"] * 0.7, 0.6)            # sporco nelle commessure della cornice
    return loc, ext

def cuscini(base, x0, x1, y0, y1, z, n, alto=0.07):
    """Cuscini sciolti appoggiati (accessorio, non imbottitura: Nico 24/12), con la conca dove ci si siede."""
    w = (x1 - x0) / n
    for i in range(n):
        cx = x0 + w * (i + 0.5); wc = w - 0.02; dc = (y1 - y0) - 0.02
        bm = tronco([(0, wc, dc, 0, 0), (alto * 0.6, wc, dc, 0, 0)])
        def loc(P, N, wc=wc, dc=dc):
            uu = np.clip(np.abs(P[:, 0]) / (wc / 2), 0, 1); vv = np.clip(np.abs(P[:, 1]) / (dc / 2), 0, 1)
            P[:, 2] += alto * 0.5 * (1 - uu ** 3) ** 0.7 * (1 - vv ** 3) ** 0.7 * smooth(0.0, alto * 0.6, P[:, 2])
            P[:, 2] -= 0.01 * legno.K["usura"] * np.exp(-((P[:, 0] / (wc * 0.3)) ** 2 + (P[:, 1] / (dc * 0.3)) ** 2)) * (P[:, 2] > 0.01)
            return P
        def posa(P, cx=cx):
            P[:, 0] += cx; P[:, 1] += (y0 + y1) / 2; P[:, 2] += z - 0.002; return P
        nm = f"cuscino_{i + 1}" if n > 1 else "cuscino"
        def ext(P, N, c, wc=wc, dc=dc):
            if not FRANGE: return c
            lato_ = np.maximum(np.abs(P[:, 0]) / (wc / 2), np.abs(P[:, 1]) / (dc / 2)) > 0.9
            fili = (0.5 + 0.5 * np.sin((P[:, 0] + P[:, 1]) * 2 * math.pi / 0.006)) * (P[:, 2] < alto * 0.3) * lato_
            return mescola(c, fili, lin((0.78, 0.6, 0.25)), 0.85)
        pezzo(nm, bm, 0.004, 2, locale=loc, posa=posa, extra=ext, spigoli=0.0, smusso=0.016, materia="tessuto")
        unisci(nm, base)
    difetto("cuscini", f"{n} cuscin{'i' if n > 1 else 'o'} sciolt{'i' if n > 1 else 'o'} in {R.usate.get('tessuto', {}).get('titolo', 'tessuto')}, conca al centro",
            "accessorio appoggiato, non imbottitura: si toglie e si sposta")

def pomolo(nome, x, y, z, r, unito):
    bm = tornio([(0, r * 0.55), (r * 0.4, r * 0.5), (r * 0.9, r), (r * 1.6, r * 0.9), (r * 2.0, r * 0.3), (r * 2.1, 0.001)], lati=12)
    def posa(P, x=x, y=y, z=z):
        P[:, 0] += x; P[:, 1] += y; P[:, 2] += z - r * 0.3; return P
    pezzo(nome, bm, VOXP, 2, posa=posa, spigoli=0.0, smusso=0.0)
    unisci(nome, unito)

# ================================================================ CEPPO
def ceppo():
    H = mis("alta", 0.42)
    r0 = R.caso("ceppo").uniform(0.15, 0.21)             # misura d'uso: tronchi da 30-42 cm (miniature, Tacuinum)
    rr = R.caso("ceppo_forma")
    prof = [(0, r0 * 1.06), (0.03, r0 * 1.02), (H * 0.5, r0 * rr.uniform(0.95, 1.0)), (H - 0.015, r0 * 0.97), (H, r0 * 0.93)]
    bm = tornio(prof, lati=24)
    ecc = rr.uniform(0.85, 1.0); taglio = rr.uniform(-0.035, 0.035)  # sezione non tonda, taglio della sega non in piano
    asce = [(rr.uniform(0, 2 * math.pi), rr.uniform(0.1, 0.9) * H) for _ in range(int(rr.integers(2, 6)))]
    def loc(P, N):
        P[:, 1] *= ecc
        a = np.arctan2(P[:, 1], P[:, 0]); rad = np.hypot(P[:, 0], P[:, 1]); lato = rad > r0 * 0.8
        cort = 0.004 * rumore(P * np.array([1, 1, 0.25]), 30, seme=11) + 0.003 * np.sin(a * 37 + rumore(P, 8, seme=3) * 3)
        P[:, :2] += (cort * lato)[:, None] * np.c_[np.cos(a), np.sin(a)]          # corteccia a solchi lungo il fusto
        for (aa, zz) in asce:                                                     # colpi d'ascia: tacche piatte sul fianco
            d = np.hypot((np.angle(np.exp(1j * (a - aa)))) * r0, (P[:, 2] - zz) * 0.5)
            P[:, :2] -= ((0.006 * smooth(0.035, 0.0, d)) * lato)[:, None] * np.c_[np.cos(a), np.sin(a)]
        sopra = P[:, 2] > H - 0.02
        P[:, 2] += sopra * (P[:, 0] * taglio * 0.3 + 0.002 * rumore(P, 25, seme=5))
        return P
    def ext(P, N, c):
        rad = np.hypot(P[:, 0], P[:, 1] / ecc); lato = smooth(r0 * 0.82, r0 * 0.92, rad) * (np.abs(N[:, 2]) < 0.7)
        c = mescola(c, lato, COL["sporco"] * 0.55 + COL["vena"] * 0.45, 0.85)                 # corteccia scura
        cerchi = 0.5 + 0.5 * np.sin(rad / r0 * 55 + rumore(P, 6, seme=2) * 2)
        c = mescola(c, (N[:, 2] > 0.7) * cerchi * 0.5, COL["vena"], 0.5)                       # anelli sulla testa
        return mescola(c, smooth(0.03, 0.0, P[:, 2]), COL["sporco"], 0.6)
    pezzo("ceppo", bm, VOX, 2, locale=loc, extra=ext, smusso=0.004, spigoli=0.002)
    difetto("ceppo", f"tronco di {2 * r0 * 100:.0f} cm segato in alto, corteccia e {len(asce)} colpi d'ascia sul fianco", "sedile di fortuna da focolare o da stalla")

# ================================================================ SGABELLO A TAVOLE
def sgabello_a_tavole():
    H = mis("alta", 0.53); W = mis("W_su_H", 0.96) * H; D = mis("D_su_H", 0.5) * H
    t = 0.028; tf = 0.024; zp = H - t
    # piano con la feritoia per la mano (sgabelli del Met e del V&A)
    fori = [] if R.caso("feritoia").random() < 0.3 else [[(x, y) for x, y in ((-0.05, -0.012), (0.05, -0.012), (0.05, 0.012), (-0.05, 0.012))]]
    bm = tavola_forata([(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], t, fori)
    def posa_p(P):
        P[:, 2] += zp + t / 2; return P
    pezzo("piano", bm, VOX, 0, posa=posa_p, smusso=0.004)
    xf = W / 2 - 0.06; df = D * 0.86; arco = mis("arco_piede", H * 0.28)
    for lato, sx in (("sinistro", 1), ("destro", -1)):
        # fianco pieno: piedi ad arco, si allarga un poco verso terra (gli sgabelli a tavole sono svasati)
        pr = [(-df / 2 - 0.02, 0), (-df / 2 + 0.06, 0), (-df / 2 + 0.07, arco * 0.7), (0, arco), (df / 2 - 0.07, arco * 0.7),
              (df / 2 - 0.06, 0), (df / 2 + 0.02, 0), (df / 2, zp + 0.003), (-df / 2, zp + 0.003)]
        bmf = prisma(pr, -tf / 2, tf / 2)
        def posa_f(P, sx=sx):
            Q = np.empty_like(P); Q[:, 0] = sx * xf + P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]; return Q
        def ext_f(P, N, c):
            return mescola(c, smooth(0.04, 0.0, P[:, 2]), COL["sporco"], 0.55)
        nm = f"fianco_{lato}"
        pezzo(nm, bmf, VOX, 2, posa=posa_f, extra=ext_f, smusso=0.003)
        unisci(nm, "piano")
    for lato, sy in (("davanti", -1), ("dietro", 1)):          # grembiule sotto il piano, incastrato nei fianchi
        nm = f"grembiule_{lato}"
        scatola(nm, -xf - tf / 2 + 0.004, xf + tf / 2 - 0.004, sy * (df / 2) - 0.0095, sy * (df / 2) + 0.0095, zp - 0.075, zp + 0.002, 0)
        unisci(nm, "piano", "fianco_*")
    if R.caso("traversa").random() < 0.6:                        # traversa passante con le zeppe (sgabelli inglesi)
        zt = arco + 0.06
        scatola("traversa", -xf - tf / 2 - 0.035, xf + tf / 2 + 0.035, -0.02, 0.02, zt, zt + 0.045, 0)
        unisci("traversa", "fianco_*")
        difetto("traversa", "traversa passante che esce dai fianchi", "incastro a tenone passante con zeppa")
    difetto("sgabello", "tavole spinate, fianchi pieni con piedi ad arco", "fattura da falegname (sgabelli del Met 1450-1640)")

# ================================================================ SEDUTE A X
def a_x(faldistorio):
    H = mis("alta", 0.94 if not faldistorio else 0.79); W = mis("W_su_H", 0.71) * H; D = mis("D_su_H", 0.51) * H
    ZS = mis("sedile_z", 0.46) if not faldistorio else min(H - 0.12, mis("sedile_z", 0.5))
    if faldistorio: W, D = min(W, 0.75), min(D, 0.62)
    legno.DORATURA = legno.DORATURA or (faldistorio and LU >= 0.7) or R.parte("doratura")
    s = 0.034 + 0.01 * LU; xs = W / 2 - 0.03
    za = ZS + 0.21 if not faldistorio else ZS + 0.08            # braccioli (dantesca) o punte coi pomoli (faldistorio)
    for lato, sx in (("sinistro", 1), ("destro", -1)):
        x = sx * xs
        # pattino a terra lungo Y, le due doghe a X ci si piantano
        nm_p = f"pattino_{lato}"
        scatola(nm_p, x - s / 2, x + s / 2, -D / 2, D / 2, 0, 0.045, 1, smusso=0.006)
        # doga che sale verso il dietro (diventa il montante dello schienale nella dantesca)
        top_b = (x, D / 2 * 0.62, H if not faldistorio else za)
        asse_da_a(f"doga_dietro_{lato}", (x, -D / 2 + 0.06, 0.03), top_b, s, s * 0.8, curva=-0.05)
        top_f = (x, -D / 2 * 0.70, za)
        asse_da_a(f"doga_davanti_{lato}", (x, D / 2 - 0.06, 0.03), top_f, s, s * 0.8, curva=0.05)
        unisci(f"doga_dietro_{lato}", nm_p, f"doga_davanti_{lato}"); unisci(f"doga_davanti_{lato}", nm_p)
        if faldistorio:
            pomolo(f"pomolo_davanti_{lato}", x, top_f[1], za + 0.012, 0.028, f"doga_davanti_{lato}")
            pomolo(f"pomolo_dietro_{lato}", x, top_b[1], za + 0.012, 0.028, f"doga_dietro_{lato}")
        else:   # bracciolo sopra la X, dalla doga del dietro fino oltre la punta davanti
            nm_b = f"bracciolo_{lato}"
            scatola(nm_b, x - 0.028, x + 0.028, -D / 2 * 0.78, D / 2 * 0.5, za - 0.012, za + 0.022, 1, smusso=0.008)
            unisci(nm_b, f"doga_davanti_{lato}", f"doga_dietro_{lato}")
            pomolo(f"pomolo_{lato}", x, -D / 2 * 0.78 + 0.02, za + 0.02, 0.022, nm_b)
    for k, y in enumerate((-D / 2 + 0.03, D / 2 - 0.03)):       # traverse a terra fra i pattini
        nm = f"traversa_terra_{k + 1}"
        scatola(nm, -xs, xs, y - 0.016, y + 0.016, 0.012, 0.048, 0); unisci(nm, "pattino_*")
    # sedile: cinghie di cuoio o stoffa tesa fra le due X, che cede un poco al centro
    yl0, yl1 = -D / 2 * 0.42, D / 2 * 0.34; ws = 2 * xs + s * 0.6
    bm = tronco([(0, ws, yl1 - yl0, 0, 0), (0.012, ws, yl1 - yl0, 0, 0)])
    def loc_s(P, N, ws=ws):
        P[:, 2] -= 0.025 * (1 - (2 * P[:, 0] / ws) ** 2).clip(0) * legno.K.get("usura", 1.0) ** 0.5; return P
    def posa_s(P):
        P[:, 1] += (yl0 + yl1) / 2; P[:, 2] += ZS - 0.012; return P
    pezzo("sedile_teso", bm, 0.003, 0, locale=loc_s, posa=posa_s, spigoli=0.0, smusso=0.004, materia="tessuto")
    unisci("sedile_teso", "doga_*")
    if not faldistorio:     # schienale: tavola (o cuoio) fra le cime delle doghe del dietro
        yb = D / 2 * 0.62
        loc, ext = riquadri(0, 1, 2 * xs - 0.01, H - za - 0.04, 0.009, -1, LU, z0=0.0)
        scatola("schienale", -xs + 0.005, xs - 0.005, yb - 0.011, yb + 0.011, za - 0.02, H - 0.03, 0, locale=None, extra=ext, smusso=0.004)
        unisci("schienale", "doga_dietro_*")
    if CON_CUSCINO or faldistorio:
        cuscini("sedile_teso", -xs + 0.01, xs - 0.01, yl0, yl1, ZS - 0.02, 1, alto=0.06)
    difetto("sedia a X", "doghe a X piantate nei pattini, sedile teso che cede al centro",
            "seduta pieghevole di rango (sella curule, dantesca); la tela cede col peso")
    if faldistorio: difetto("faldistorio", "baldacchino e pedana della scheda non ancora costruiti", "parti della scena, non del seggio")

# ================================================================ SEDUTE A CASSA
def a_cassa(quale):
    if quale == "onore":
        H = mis("alta", 1.82); L = mis("W_su_H", 0.4) * H; D = mis("D_su_H", 0.28) * H; braccioli = True; n_cus = 1
    elif quale == "spalliera":
        H = mis("alta", 0.92); L = mis("lunga", 2.2); D = mis("D_su_H", 0.47) * H; braccioli = True; n_cus = max(1, int(round(L / 0.6)))
    else:   # cassapanca: con spalliera se la scheda la dà alta, senza se bassa
        H = mis("alta", 0.9); L = mis("lunga", 1.85); D = mis("profonda", 0.5); braccioli = R.caso("braccioli_cassa").random() < 0.5
        n_cus = max(1, int(round(L / 0.6)))
    D = max(D, 0.44); ZS = mis("sedile_z", 0.45) if quale != "onore" else 0.47
    spall = H > ZS + 0.25
    t = 0.026; zb = 0.03                                         # tavole da 26 mm; zoccolo a terra
    za = ZS + 0.24                                               # altezza dei braccioli a pannello
    yb = D / 2 - t / 2                                           # schienale in fondo
    # zoccolo (cornice a terra)
    scatola("zoccolo", -L / 2 - 0.01, L / 2 + 0.01, -D / 2 - 0.01, D / 2 + 0.01, 0, zb + 0.012, 0, smusso=0.006)
    # fronte della cassa a specchiature
    n_spec = max(1, int(round(L / 0.42)))
    LU_ = 0.6 if DECORO == "intaglio_a_pergamena" else 0.3        # la pergamena la decide la variabile «decoro» (che sale col lusso)
    if DECORO == "intarsio": NOTE_VAR["decoro"] = "non ancora costruito sulle sedute a cassa"
    loc, ext = riquadri(0, n_spec, L, ZS - zb - 0.03, t / 2, -1, LU_, z0=0.0)
    scatola("fronte", -L / 2, L / 2, -D / 2, -D / 2 + t, zb, ZS - 0.03, 0, locale=loc, extra=ext)
    unisci("fronte", "zoccolo")
    # fianchi: fino al sedile, o fino ai braccioli (pannelli pieni che fanno da bracciolo)
    zf = za if braccioli else ZS - 0.03
    for lato, sx in (("sinistro", 1), ("destro", -1)):
        nm = f"fianco_{lato}"
        x0, x1 = (L / 2 - t, L / 2) if sx > 0 else (-L / 2, -L / 2 + t)
        scatola(nm, x0, x1, -D / 2, D / 2, zb, zf, 1)
        unisci(nm, "zoccolo", "fronte")
        if braccioli:
            nmb = f"bracciolo_{lato}"
            bx0, bx1 = (L / 2 - 0.05, L / 2 + 0.01) if sx > 0 else (-L / 2 - 0.01, -L / 2 + 0.05)
            scatola(nmb, bx0, bx1, -D / 2 - 0.02, D / 2, zf - 0.003, zf + 0.03, 1, smusso=0.008)
            unisci(nmb, nm)
    # dietro: fino al sedile, o fino in cima se c'è la spalliera (a specchiature anche lei)
    ztop = H - (0.09 if quale == "onore" else 0.0) if spall else ZS - 0.03
    loc_d, ext_d = riquadri(0, n_spec, L - 2 * t, ztop - ZS - 0.02 if spall else 0.1, t / 2, -1, LU_, z0=ZS + 0.02 - zb) if spall else (None, None)
    scatola("dietro", -L / 2 + t - 0.003, L / 2 - t + 0.003, D / 2 - t, D / 2, zb, ztop, 0, locale=loc_d, extra=ext_d)
    unisci("dietro", "zoccolo", "fianco_*")
    # sedile: coperchio della cassa, con le cerniere sul dietro e la serratura sul davanti
    scatola("coperchio", -L / 2 + t - 0.002, L / 2 - t + 0.002, -D / 2 - 0.012, D / 2 - t + 0.002, ZS - 0.03, ZS, 0, smusso=0.005)
    unisci("coperchio", "fronte", "fianco_*", "dietro")
    if quale != "spalliera" or R.caso("serratura").random() < 0.4:
        bm = tronco([(0, 0.07, 0.004, 0, 0), (0.09, 0.07, 0.004, 0, 0)])
        def posa_s(P):
            P[:, 1] += -D / 2 - 0.001; P[:, 2] += ZS - 0.03 - 0.1; return P
        def ext_s(P, N, c):
            return np.where((np.hypot(P[:, 0], P[:, 2] - 0.05) < 0.008)[:, None], np.array([0.02, 0.02, 0.02]), c)
        pezzo("serratura", bm, VOXP, 2, posa=posa_s, extra=ext_s, spigoli=0.0, smusso=0.001, materia="oggetto", colore=(0.09, 0.08, 0.075))
        unisci("serratura", "fronte")
        difetto("serratura", "bocchetta di ferro sul fronte, sotto il coperchio", "il sedile è il coperchio di una cassa per la biancheria")
    if quale == "onore":
        # cresta in cima allo schienale: tavola sagomata con i pinnacoli (traforo gotico, Met 1450-1530)
        zc = ztop; hc = 0.09
        pr = [(-L / 2, 0), (L / 2, 0), (L / 2, hc * 0.6)] + [(L / 2 - L * k / 8, hc * (0.6 + 0.4 * (k % 2))) for k in range(1, 8)] + [(-L / 2, hc * 0.6)]
        bmc = prisma(pr, -t / 2, t / 2)
        def posa_c(P):
            Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = yb + P[:, 2]; Q[:, 2] = zc - 0.004 + P[:, 1]; return Q
        pezzo("cresta", bmc, VOX, 0, posa=posa_c, smusso=0.003)
        unisci("cresta", "dietro")
        for k, sx in enumerate((1, -1)):
            pomolo(f"pinnacolo_{k + 1}", sx * (L / 2 - t / 2), yb, zc + hc * 0.6, 0.02, "cresta")
        if R.parte("poggiapiedi"):
            scatola("poggiapiedi", -L / 2 + 0.03, L / 2 - 0.03, -D / 2 - 0.3, -D / 2 - 0.008, 0, 0.12, 0, smusso=0.006)
            unisci("poggiapiedi", "zoccolo")
            difetto("poggiapiedi", "pedana davanti al seggio", "chi siede in alto non tocca terra: segno di rango")
    if CON_CUSCINO and STOFFE != "drappo_steso_bancale":
        cuscini("coperchio", -L / 2 + t + 0.01, L / 2 - t - 0.01, -D / 2, D / 2 - t, ZS, n_cus)
    if STOFFE == "drappo_steso_bancale":
        # bancale: drappo steso sul sedile che ricade davanti (e sullo schienale se c'è), stoffa della scheda
        dl = L - 2 * t - 0.02; cade = min(0.25, ZS - 0.12)
        bm = tronco([(0, dl, D - t + 0.016, 0, 0), (0.006, dl, D - t + 0.016, 0, 0)])     # copre anche il labbro del coperchio
        def loc_b(P, N, dl=dl):
            P[:, 2] += 0.003 * np.sin(P[:, 0] * 40 + rumore(P, 6, seme=4) * 2); return P
        def posa_b(P):
            P[:, 1] += -t / 2 - 0.008; P[:, 2] += ZS; return P
        pezzo("bancale", bm, 0.004, 0, locale=loc_b, posa=posa_b, spigoli=0.0, smusso=0.003, materia="tessuto")
        bmd = tronco([(0, dl, 0.006, 0, 0), (cade, dl, 0.006, 0, 0)])
        def loc_d(P, N):
            P[:, 1] -= 0.004 * np.sin(P[:, 0] * 45) * (P[:, 2] / cade); return P
        def posa_d(P):
            Q = P.copy(); Q[:, 1] = -D / 2 - 0.017 + P[:, 1]; Q[:, 2] = ZS + 0.005 - P[:, 2]; return Q
        pezzo("bancale_ricade", bmd, 0.004, 0, locale=loc_d, posa=posa_d, spigoli=0.0, smusso=0.003, materia="tessuto")
        unisci("bancale", "coperchio"); unisci("bancale_ricade", "bancale")
        difetto("bancale", "drappo steso sul sedile che ricade davanti", "stoffe: bancale (si stende sulle panche nelle sale)")
    # decoro della scheda: stemma al centro del fronte; pergamena già nelle specchiature dal lusso, forzata dal decoro
    if DECORO == "stemma":
        yf = -D / 2 - 0.0015; zg = (zb + ZS - 0.03) / 2
        pts = [(-0.05, 0.05), (0.05, 0.05), (0.05, -0.01), (0.0, -0.06), (-0.05, -0.01)]
        bm = bmesh.new(); vs = [bm.verts.new((x, yf, zg + z)) for x, z in pts]; vs2 = [bm.verts.new((x, yf - 0.006, zg + z)) for x, z in pts]
        bm.faces.new(vs[::-1]); bm.faces.new(vs2)
        for i in range(5): bm.faces.new((vs[i], vs[(i + 1) % 5], vs2[(i + 1) % 5], vs2[i]))
        st_col = [lin((0.45, 0.05, 0.04)), lin((0.05, 0.10, 0.40))][int(R.caso("stemma").integers(0, 2))]
        pezzo("stemma", bm, 0.0015, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=st_col,
              extra=lambda P, N, c: mescola(c, (np.abs(P[:, 0]) < 0.01).astype(float), lin((0.8, 0.62, 0.2)), 0.9))
        unisci("stemma", "fronte"); difetto("decoro", "stemma dipinto al centro del fronte", "stemma (scheda delle variabili)")
    elif DECORO == "tornitura": NOTE_VAR["decoro"] = "non si applica: la seduta a cassa non ha gambe da tornire"
    elif DECORO == "traforo_gotico": difetto("decoro", "traforo gotico reso come le specchiature (approssimato)", "traforo gotico (scheda delle variabili)")
    difetto("cassa", f"seduta a cassa chiusa fino a terra, {n_spec} specchiature{' a pergamena' if LU_ >= 0.55 else ''}",
            "mobile da camera e da sala: siede e contiene")

FORME = {"tipo.ceppo": ceppo, "tipo.sgabello-a-tavole": sgabello_a_tavole,
         "tipo.sedia-a-x": lambda: a_x(False), "tipo.faldistorio": lambda: a_x(True),
         "tipo.sedia-d-onore": lambda: a_cassa("onore"), "tipo.cassapanca": lambda: a_cassa("cassa"),
         "tipo.panca-con-spalliera": lambda: a_cassa("spalliera")}
FORME[TIPO]()
if TIPO not in ("tipo.sedia-d-onore", "tipo.cassapanca", "tipo.panca-con-spalliera"):
    if DECORO not in ("nessuno", "") and not (DECORO == "tornitura" and TIPO in ("tipo.faldistorio",)):
        NOTE_VAR.setdefault("decoro", f"non ancora costruito su {TIPO.split('.')[-1].replace('-', ' ')}")
    if STOFFE == "drappo_steso_bancale": NOTE_VAR["stoffe"] = "non si applica a una seduta singola"
    if STOFFE != "nessuna" and TIPO in ("tipo.ceppo", "tipo.sgabello-a-tavole"): NOTE_VAR.setdefault("stoffe", "non ancora costruito su ceppo e sgabello")
for _g, _st in NOTE_VAR.items():
    if _g in R.registro.get("variabili", {}): R.registro["variabili"][_g]["stato"] = _st
