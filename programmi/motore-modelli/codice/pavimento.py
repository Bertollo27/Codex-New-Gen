# Pavimento in assi posate per il lungo, come pezzo della libreria di regole (24/12).
# Libreria: assi(X0, X1, Y0, Y1, seme, P, mat, eta, porta, posto, sporco, passaggio, rumore) -> U, V, profondità, colore.
#   La usano stanza.py (pavimento dell'angolo, con il passaggio porta -> posto a tavola) e questo script (tratto a sé).
# Uso a sé:  python3 pavimento.py SEME CARTELLA   (SCHEDE='{"materiale":"quercia"}', CURSORI='{"usura":1,...}')
#   -> CARTELLA/pavimento.blend + pavimento.json. Il tratto a sé ha una porta su un lato scelta dal seme:
#      il passaggio consumato va dalla porta a un punto dentro, come in una stanza vera.
# Colori: dalla scheda del legno (regole/materiali/legno-*.json); misure da regole/pavimento.json.
import math, os, sys, json
import numpy as np

def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rumore2(U, V, freq, n=6, seme=0):
    r = np.random.default_rng(seme); acc = np.zeros_like(U)
    for i in range(n):
        a = r.random() * math.pi; f = freq * (0.6 + 0.8 * r.random())
        acc += np.sin(2 * math.pi * f * (U * math.cos(a) + V * math.sin(a)) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)

def assi(X0, X1, Y0, Y1, seme, P, mat, eta=1.0, porta=None, posto=None, sporco=0.0, passaggio=0.0, storte=0.0006, du=0.005):
    """P: asse_largo, asse_largo_campo, asse_lungo, asse_lungo_campo, travetti_passo. mat: scheda materiale/1 del legno.
    Lo sporco sta lungo i lati X0 e Y1 (i muri dietro e sinistro della stanza)."""
    U, V = np.meshgrid(np.arange(X0, X1 + du, du), np.arange(Y0, Y1 + du, du), indexing="ij")
    r = np.random.default_rng(seme)
    PER_X = (X1 - X0) >= (Y1 - Y0)
    A, B = (U - X0, Y1 - V) if PER_X else (Y1 - V, U - X0)
    LA, LB = (X1 - X0, Y1 - Y0) if PER_X else (Y1 - Y0, X1 - X0)
    AL_m, AL_c, AS_m, AS_c = P["asse_largo"], P["asse_largo_campo"], P["asse_lungo"], P["asse_lungo_campo"]
    yb = [0.0]
    while yb[-1] < LB + 0.2: yb.append(yb[-1] + float(np.clip(r.uniform(0.85, 1.15) * AL_m, *AL_c)))
    yb = np.array(yb)
    fila = np.clip(np.searchsorted(yb, B, side="right") - 1, 0, len(yb) - 2)
    ya_, yz_ = yb[fila], yb[fila + 1]
    nt = int(LA / AS_c[0]) + 3                                        # teste delle assi sfalsate per fila
    teste = [np.cumsum(np.r_[-r.uniform(0, AS_m), np.clip(r.uniform(0.6, 1.4, nt) * AS_m, *AS_c)]) for _ in range(len(yb))]
    pezzo = np.zeros(U.shape, int); xa = np.zeros(U.shape); xz = np.zeros(U.shape)
    for f in range(len(yb) - 1):
        m = fila == f; tt = teste[f]; j = np.clip(np.searchsorted(tt, A[m], side="right") - 1, 0, len(tt) - 2)
        pezzo[m] = f * 100 + j; xa[m] = tt[j]; xz[m] = tt[j + 1]
    bordo = np.minimum(np.minimum(B - ya_, yz_ - B), np.minimum(A - xa, xz - A))
    fes = 0.0016; dentro = smooth(fes, fes + 0.0025, bordo); pid = pezzo
    off = r.normal(0, storte, pid.max() + 1)[pid]                      # assi non complanari
    coppa = 0.0005 * (1 - ((B - (ya_ + yz_) / 2) / ((yz_ - ya_) / 2)) ** 2)
    dep = dentro * (off - coppa) - (1 - dentro) * 0.003
    pas = np.zeros(U.shape)
    if porta is not None and posto is not None and passaggio > 0:      # passaggio consumato porta -> posto
        a = np.array(porta, float); b = np.array(posto, float); ab = b - a
        t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(U - (a[0] + ab[0] * t), V - (a[1] + ab[1] * t))
        pas = smooth(0.42, 0.1, d + 0.06 * rumore2(U, V, 1.8, 4, seme + 11)) * min(passaggio / 0.6, 1.6)
    dep = dep - 0.0006 * pas * dentro; pas = np.clip(pas, 0, 1)
    # venatura (anelli quasi paralleli, centro per asse), colori dalla scheda del legno
    c0 = {k: lin(v) for k, v in mat["colori"].items()}; passo = mat.get("passo_anelli", 0.005); contr = mat.get("contrasto_vena", 0.5)
    cu = r.normal(0, 0.06, pid.max() + 1)[pid]; cv = r.choice([-1, 1], pid.max() + 1)[pid] * r.uniform(0.05, 0.12, pid.max() + 1)[pid]
    w = rumore2(A * 0.08, B, 9, 5, seme + 12)
    rr = np.hypot((B - (ya_ + yz_) / 2) - cu, cv) + 0.0012 * w + 0.002 * np.sin(A * 3 + pid)
    anelli = smooth(0.55, 0.95, 0.5 + 0.5 * np.sin(rr * 2 * math.pi / passo)) * contr
    tinta = 1 - 0.10 * (eta - 1)                                       # come legno.py: col tempo un po' più scuro
    base = c0["base"] * tinta * (0.85 + 0.3 * r.random(pid.max() + 1))[pid][..., None]
    col = base * (1 - anelli * (1 - 0.6 * pas))[..., None] + c0["vena"][None, None, :] * (anelli * (1 - 0.6 * pas))[..., None]
    col = col + np.minimum(c0["chiaro"] * 1.15, 1) * 0.35 * pas[..., None] - col * 0.35 * pas[..., None]
    fessura = c0["vena"] * 0.18
    col = col * (1 - 0.8 * (1 - dentro))[..., None] + fessura * 0.8 * (1 - dentro)[..., None]
    if sporco > 0:                                                     # sporco lungo i muri: la scopa non arriva
        mur = smooth(0.09, 0.0, np.minimum(U - X0, Y1 - V))
        col = col * (1 - sporco * mur[..., None]) + c0["vena"] * 0.3 * sporco * mur[..., None]
    for xt in np.arange(r.uniform(0.15, P["travetti_passo"]), LA, P["travetti_passo"]):   # chiodi: due per asse a ogni travetto
        for f in range(len(yb) - 1):
            for yy in (yb[f] + 0.03, yb[f + 1] - 0.03):
                sel = (np.abs(A - xt) < 0.02) & (np.abs(B - yy) < 0.02)
                if not sel.any(): continue
                d = np.hypot(A[sel] - xt - r.normal(0, 0.004), B[sel] - yy)
                ch = smooth(0.0045, 0.0028, d); col[sel] = col[sel] * (1 - 0.85 * ch[:, None]) + c0["vena"] * 0.12 * 0.85 * ch[:, None]
                dep[sel] = dep[sel] - 0.0006 * ch
    return U, V, dep, col, {"per_x": PER_X, "asse_largo_m": AL_m}

def misure_assi(R):
    d = R.dati["misure"]
    return {"asse_largo": R.misura("asse_largo"), "asse_largo_campo": d["asse_largo"]["campo"],
            "asse_lungo": R.misura("asse_lungo"), "asse_lungo_campo": d["asse_lungo"]["campo"], "travetti_passo": R.misura("travetti_passo")}

if __name__ == "__main__":
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from schede import RegoleSchede
    from muro import lastra_blender
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = RegoleSchede("pavimento", SEME)        # legno e stato dalle schede
    LX, LY = R.misura("lato_x"), R.misura("lato_y"); P = misure_assi(R)
    rp = R.caso("porta"); lato = int(rp.integers(4))
    porta = [(rp.uniform(0.3, LX - 0.3), 0.0), (LX, rp.uniform(0.3, LY - 0.3)), (rp.uniform(0.3, LX - 0.3), LY), (0.0, rp.uniform(0.3, LY - 0.3))][lato]
    posto = (rp.uniform(0.3 * LX, 0.7 * LX), rp.uniform(0.3 * LY, 0.7 * LY))
    PAS = R.segno("passaggio") or 0.0; SP = R.segno("sporco_bordi") or 0.0
    U, V, dep, col, info = assi(0.0, LX, 0.0, LY, SEME * 100 + 5, P, R.materiale, R.cursori["eta"], porta, posto, SP, PAS,
                                storte=R.segno("assi_storte") or 0.0)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lastra_blender("pavimento", U, V, dep, col, lambda U, V, d: np.stack([U - LX / 2, V - LY / 2, d], -1), 0.08)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pavimento.blend"))
    json.dump({"seme": SEME, "legno": R.materiale["titolo"], "regole": R.registro, "porta": porta, "posto": posto,
               "ingombro_m": [round(LX, 3), round(LY, 3), 0.01], "assi_per_x": bool(info["per_x"])},
              open(os.path.join(OUT, "pavimento.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PAVIMENTO OK", round(LX, 2), round(LY, 2), R.materiale["titolo"])
