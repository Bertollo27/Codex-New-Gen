# Telaio del tessitore con filatoio, arcolaio, conocchia e incannatoio (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 telaio.py SEME CARTELLA      (SCHEDE='{"tipo":"telaio_a_pedali_stretto","licci":"quattro_licci","lusso":0.3}')
#   -> CARTELLA/telaio.blend + telaio.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice. Telaio orizzontale a pedali (Ypres c. 1310, Hausbuch Mendel dal 1425): quattro montanti
# col castello alto, subbio del petto davanti, subbio del tessuto sotto (rotolo di tela), subbio dell'ordito dietro (rotolo
# di filo), traversa posteriore, bacchette d'invergatura, licci appesi (carrucole, rullo o leve) e legati ai pedali, cassa
# battente col pettine (appesa in alto o sui perni in basso), panca. Ordito e licci sono veli di fili (immagine con
# trasparenza, un filo ogni 2-3 mm): due falde che si aprono nel passo ai licci e si chiudono alla linea del tessuto.
# Telaio verticale a pesi (Hoffmann 1964): due ritti appoggiati al muro, subbio in alto col tessuto, bacchetta dei licci sulle
# forcelle, ordito che scende a fasci fino ai pesi d'argilla.
# Attorno (scheda): ruota grande da filare (Future Museum: lunga 1,26 m, ruota 81 cm), arcolaio, conocchia, incannatoio,
# orditoio a muro, cesta di gomitoli e matasse, panno piegato.
# Variabili dalla scheda ricerca-reale/schede-variabili/telaio_tessitore.json; tinte in regole/materiali/tinte/telaio.json.
# Coordinate comuni agli impianti: muro di fondo sul piano y=0, chi guarda sta a y<0, z=0 pavimento. Il tessitore siede
# davanti (y più negativo) e guarda verso il muro (+y): la sua destra è +x.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, colora)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("telaio", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "telaio_tessitore", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "telaio.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("telaio_", "", 1): v for k, v in TINTE.items()}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 71)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte, con le coerenze della scheda
    tipo = S.una("tipo", "forma_base", "tipo")
    A_PESI = tipo == "telaio_verticale_a_pesi"; LARGO2 = tipo == "telaio_largo_a_due"
    disegno = S.una("disegno", "sopra_addosso", "disegno")
    licci = S.una("licci", "struttura", "licci", ammessi=["tre_licci", "quattro_licci"] if disegno == "saia_diagonale" else None)
    NL = {"due_licci": 2, "tre_licci": 3, "quattro_licci": 4}[licci]
    sospensione = S.una("sospensione", "struttura", "sospensione")
    cassa = S.una("cassa", "struttura", "cassa")
    arresto = S.una("arresto", "struttura", "arresto")
    sedile = S.una("sedile", "struttura", "sedile", ammessi=["panca_lunga_per_due"] if LARGO2 else ["panca_incastrata", "sgabello"])
    tela = S.una("tela", "sopra_addosso", "tela")
    sul_telaio = S.insieme("sul_telaio", "sopra_addosso", "sul_telaio")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    accanto = S.insieme("accanto", "attorno", "accanto")
    posto = S.una("posto", "attorno", "posto")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    filato = S.una("filato", "materiali_finitura_decoro", "filato")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)

    # ------------------------------------------------------------------ misure
    WT_ = S.misura("larghezza_tela", tipo)
    LT = S.misura("lunghezza_telaio"); HP = S.misura("altezza_petto"); HC = S.misura("altezza_castello")
    NPESI = int(S.misura("pesi_dell_ordito"))
    WF = WT_ + (0.5 if LARGO2 else 0.36)                                  # larghezza del telaio fra i montanti
    SEZ = 0.11 if LARGO2 else 0.09
    R.registro["misure"].update({"larghezza_tela": round(WT_, 3), "lunghezza_telaio": round(LT, 3), "altezza_petto": round(HP, 3),
                                 "altezza_castello": round(HC, 3), "licci": NL})

    # ------------------------------------------------------------------ colori dei fili
    g_f = np.random.default_rng(SEME + 5)
    if filato == "lana_naturale":
        FILI = [TINTE[g_f.choice(["lana_bianca", "lana_grigia", "lana_bruna"], p=[0.55, 0.25, 0.2])]]
    elif filato == "lino":
        FILI = [TINTE[g_f.choice(["lino_crudo", "lino_imbiancato"], p=[0.7, 0.3])]]
    else:
        FILI = [TINTE[g_f.choice(["guado", "robbia", "reseda", "noce"], p=[0.35, 0.3, 0.2, 0.15])]]
    ORDITO = np.array(FILI[0], float)
    # righe e quadri: un secondo colore (tinto) sull'ordito, i quadri anche sulla trama
    SECONDO = np.array(TINTE[g_f.choice(["guado", "robbia", "reseda", "lana_bruna"])], float)
    TRAMA = ORDITO if disegno != "quadri" else ORDITO
    PASSO = {"lana_naturale": 0.0024, "lana_tinta": 0.0022, "lino": 0.0016}[filato]

    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95); m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.5, metallo=0.8)
    m_coccio = materiale_vertici(LG, "coccio", None, ruvido=0.9)
    MU = Murature(R, SEME, ETA)

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, lucido=0.0, **k):
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if lucido: c = mix(c * 0.88, np.full(len(P), 0.35 * lucido), c * 1.18 + 0.015)
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=ex, **k)
    def asta(nome, a, b, sy, sz, **k):
        bm, ps = trave_fra(a, b, sy, sz); return W(nome, bm, 0, posa=ps, **k)
    def tondo(nome, a, b, r, lati=14, **k):
        """Subbio, bacchetta, fuso: cilindro da a a b."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = float(np.linalg.norm(d))
        bm = LG.tornio([(0, r), (L, r)], lati)
        yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
        ps = lambda P: ruota(ruota(ruota(P, "y", math.pi / 2), "y", -pit), "z", yaw) + a
        return W(nome, bm, 2, posa=ps, **k)
    def ferro(nome, bm, posa=None):
        c = SC_([0.2, 0.19, 0.18])
        return solido(LG, nome, bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None], m_ferro, posa=posa)
    def filo(nome, punti, r=0.0018, col=None):
        c = SC_(col if col is not None else ORDITO)
        return solido(LG, nome, tubo(punti, r, 5), 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.9 + 0.1 * LG.rumore(P, 200, 2, 3))[:, None], m_fibra)

    # ------------------------------------------------------------------ teli con immagine (anche trasparente): ordito, licci, pettine, tessuto
    def immagine_rgba(nome, rgb, alpha=None):
        nu, nv = rgb.shape[:2]; img = bpy.data.images.new(nome, nu, nv, alpha=alpha is not None, float_buffer=False)
        srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.clip(rgb, 0, 1) ** (1 / 2.4) - 0.055)
        a = np.ones((nu, nv, 1)) if alpha is None else alpha[..., None]
        img.pixels.foreach_set(np.concatenate([np.clip(srgb, 0, 1), a], -1).transpose(1, 0, 2).astype(np.float32).ravel())
        img.file_format = "PNG" if alpha is not None else "JPEG"; img.pack(); return img
    def telo(nome, rgb, posa_uv, nu=24, nv=24, alpha=None, ruvido=0.9, doppio=True):
        """Foglio a griglia rada (nu × nv) con l'immagine rgb (e trasparenza) stesa sopra: posa_uv(u, v) -> punti, u, v in [0, 1]."""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
        P = posa_uv(u, v).reshape(-1, 3); idx = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new(nome); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
        me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.add(len(q))
        me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4)); me.update()
        uvs = np.stack([u.ravel(), v.ravel()], -1); me.uv_layers.new(name="UV").data.foreach_set("uv", uvs[q.ravel()].ravel())
        m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = ruvido
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = immagine_rgba(nome, rgb, alpha); nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
        if alpha is not None:
            rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"; nt.links.new(tx.outputs["Alpha"], rnd.inputs[0]); nt.links.new(rnd.outputs[0], p.inputs["Alpha"])
        m.use_backface_culling = False; me.materials.append(m)
        o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); o.data.shade_smooth(); return o

    def fili_img(L_u, n_v=8, passo=PASSO, col=ORDITO, righe=None, rotti=0, seme=0, spessore=0.6):
        """Immagine di fili paralleli lungo v: un pixel ogni passo/4 lungo u; righe = (larghezza_m, colore) a fasce."""
        px = passo / 4; nu = max(8, int(L_u / px)); x = np.arange(nu) * px
        fase = (x / passo) % 1.0; prof = np.clip(1 - np.abs(fase - 0.5) / (spessore / 2), 0, 1)
        a = (prof > 0.05).astype(float)
        g = np.random.default_rng(seme); var = 1 + 0.08 * g.normal(size=int(L_u / passo) + 2)[(x / passo).astype(int)]
        c = np.repeat(SC_(col)[None], nu, 0) * (0.72 + 0.28 * prof)[:, None] * var[:, None]
        if righe:
            w, c2 = righe; fascia = ((x // w) % 4 == 1)
            c[fascia] = SC_(c2) * (0.72 + 0.28 * prof[fascia])[:, None]
        rgb = np.repeat(c[:, None], n_v, 1); al = np.repeat(a[:, None], n_v, 1)
        return rgb, al

    def tessuto_img(L_u, L_v, passo=PASSO, seme=0, sporco_bordo=0.0):
        """Tessuto: incrocio di ordito (lungo v) e trama (lungo u) a tela, saia 2/2, righe o quadri; un pixel ~ passo/3."""
        px = passo / 3; nu, nv = max(8, int(L_u / px)), max(8, int(L_v / px))
        U, V = np.meshgrid(np.arange(nu) * px, np.arange(nv) * px, indexing="ij")
        i = (U / passo).astype(int); j = (V / (passo * 1.1)).astype(int)
        fu = (U / passo) % 1; fv = (V / (passo * 1.1)) % 1
        if disegno == "saia_diagonale": su = ((i + j) % 4) < 2
        else: su = ((i + j) % 2) == 0
        g = np.random.default_rng(seme)
        c_ord = np.repeat(np.repeat(SC_(ORDITO)[None, None], nu, 0), nv, 1)
        c_tra = c_ord.copy()
        if disegno in ("righe_colorate", "quadri"):
            w = g.uniform(0.02, 0.06); f = ((U // w) % 4 == 1); c_ord[f] = SC_(SECONDO)
            if disegno == "quadri": c_tra[((V // w) % 4 == 1)] = SC_(SECONDO); c_tra[((V // w) % 4 == 1) & ~f] = SC_(SECONDO) * 0.85
        rilievo = np.where(su, 0.75 + 0.25 * np.sin(math.pi * fv), 0.75 + 0.25 * np.sin(math.pi * fu))
        col = np.where(su[..., None], c_ord, c_tra) * rilievo[..., None]
        # fili un po' diversi (filato a mano): la trama cambia a fasce come cambia la spola
        col *= (1 + 0.05 * g.normal(size=nv + 1)[np.minimum(j, nv)])[..., None]
        col *= (0.93 + 0.07 * vrum(U.shape, max(4, int(0.05 / px)), seme + 1))[..., None]
        return col

    # ------------------------------------------------------------------ dove sta il telaio
    STANZA = 6.0
    if A_PESI:
        LT = 0.7; Y_MURO_T = 0.0
    Y_B = -0.45 - (1.0 if posto == "in_mezzo_alla_stanza" else 0.0)      # filo dietro del telaio (subbio dell'ordito)
    Y_F = Y_B - LT                                                        # filo davanti (subbio del petto)
    X_T = 0.0 if posto != "vicino_alla_porta" else -0.9
    FINESTRA = None; PORTA = None
    if posto == "davanti_alla_finestra" or A_PESI: FINESTRA = (X_T + (0.0 if not A_PESI else WF / 2 + 0.9), 1.05, 0.75, 0.95)
    elif posto == "in_mezzo_alla_stanza": FINESTRA = (X_T + WF / 2 + 1.0, 1.05, 0.75, 0.95)
    if posto == "vicino_alla_porta": PORTA = (X_T + WF / 2 + 0.9, 0.0, 0.95, 1.95)

    POSTI = []                                                            # ingombri a terra già presi (x, y, r)
    def posto_libero(r, xr=None, yr=(-3.6, -0.25)):
        xr = xr or (-STANZA / 2 + r + 0.15, STANZA / 2 - r - 0.15)
        for _ in range(300):
            x = rr.uniform(*xr); y = rr.uniform(*yr)
            if all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI): POSTI.append((x, y, r)); return x, y
        return None

    # ================================================================== TELAIO ORIZZONTALE A PEDALI
    if not A_PESI:
        x0, x1 = X_T - WF / 2, X_T + WF / 2
        POSTI.append((X_T, (Y_F + Y_B) / 2, max(WF, LT) / 2 + 0.2)); POSTI.append((X_T, Y_F - 0.6, 0.5))
        # montanti: davanti e dietro, alti fino al castello; sotto e sopra le traverse lunghe dei fianchi
        for nome, x in (("sx", x0), ("dx", x1)):
            for y, lbl in ((Y_F, "davanti"), (Y_B, "dietro")):
                W(f"montante_{lbl}_{nome}", trave(HC, SEZ, SEZ), 0, posa=lambda P, x=x, y=y: ruota(P, "y", -math.pi / 2) + [x, y, 0.0], lucido=0.3 if lbl == "davanti" else 0)
            asta(f"fianco_basso_{nome}", (x, Y_F - 0.06, 0.13), (x, Y_B + 0.06, 0.13), SEZ * 0.9, SEZ * 1.1)
            asta(f"fianco_alto_{nome}", (x, Y_F - 0.1, HC - 0.05), (x, Y_B + 0.1, HC - 0.05), SEZ * 0.9, SEZ * 1.2)
            asta(f"fianco_medio_{nome}", (x, Y_F, HP - 0.18), (x, Y_B, HP - 0.18), SEZ * 0.7, SEZ * 0.8)
        for y, lbl in ((Y_F, "davanti"), (Y_B, "dietro")):
            asta(f"traversa_bassa_{lbl}", (x0 - 0.05, y, 0.13), (x1 + 0.05, y, 0.13), SEZ * 0.9, SEZ)
        asta("traversa_alta_dietro", (x0 - 0.05, Y_B, HC - 0.05), (x1 + 0.05, Y_B, HC - 0.05), SEZ * 0.9, SEZ)
        Y_H = Y_F + min(0.62, LT * 0.36)                                  # licci
        Y_INV = Y_H + 0.28                                                # bacchette d'invergatura
        Y_FELL = Y_F + 0.24 + {"appena_ordita": 0.0, "a_meta": 0.03, "quasi_finita": 0.05}[tela]   # linea del tessuto
        Y_REED = Y_FELL + 0.06 + 0.05 * rr.random()
        # trave alta trasversale sopra i licci (porta carrucole, rullo o leve)
        asta("trave_dei_licci", (x0 - 0.12, Y_H + 0.02, HC + 0.04), (x1 + 0.12, Y_H + 0.02, HC + 0.04), 0.1, 0.1)
        # subbio del petto (squadrato, lucido dove poggiano i polsi), traversa posteriore
        W("subbio_del_petto", trave(WF + 0.14, 0.09, 0.075, centrata=True), 0, posa=posa_rt(0, (X_T, Y_F - 0.02, HP)), lucido=1.0 if "subbio_lucido_d_uso" in segni else 0.4)
        W("traversa_posteriore", trave(WF + 0.14, 0.08, 0.08, centrata=True), 0, posa=posa_rt(0, (X_T, Y_B + 0.02, HP)))
        # subbio del tessuto e subbio dell'ordito, coi rotoli
        RT0, RO0 = 0.045, 0.055
        rot_t = {"appena_ordita": 0.006, "a_meta": 0.035, "quasi_finita": 0.07}[tela]
        rot_o = {"appena_ordita": 0.11, "a_meta": 0.075, "quasi_finita": 0.025}[tela]
        Z_T, Y_T = 0.48, Y_F + 0.06; Z_O, Y_O = 0.62, Y_B - 0.12
        for nome, z, y, r0 in (("subbio_del_tessuto", Z_T, Y_T, RT0), ("subbio_dell_ordito", Z_O, Y_O, RO0)):
            tondo(nome, (x0 - 0.16, y, z), (x1 + 0.16, y, z), r0, 12)
        # rotoli: tessuto avvolto (immagine del tessuto) e filo avvolto (fili fitti)
        def rotolo(nome, y, z, r, rgb, alpha=None):
            return telo(nome, rgb, lambda u, v: np.stack([X_T - WT_ / 2 + u * WT_, y + r * np.sin(v * 2 * math.pi), z + r * np.cos(v * 2 * math.pi)], -1), 6, 28, alpha)
        if rot_t > 0.008: rotolo("rotolo_di_tessuto", Y_T, Z_T, RT0 + rot_t, tessuto_img(WT_, 2 * math.pi * (RT0 + rot_t), seme=SEME + 11))
        rgb_o, _ = fili_img(WT_, 32, spessore=1.0)
        rotolo("rotolo_d_ordito", Y_O, Z_O, RO0 + rot_o, rgb_o * (0.9 + 0.1 * vrum(rgb_o.shape[:2], 3, SEME + 12))[..., None])
        # fianchi dei rotoli (dischi di filo avvolto, si vedono di lato)
        for s in (-1, 1):
            for nome, y, z, r0, rr_, rgb in (("tessuto", Y_T, Z_T, RT0, rot_t, None), ("ordito", Y_O, Z_O, RO0, rot_o, None)):
                if rr_ < 0.008: continue
                bm = LG.tornio([(0, r0), (0.002, r0 + rr_), (0.004, r0 + rr_ - 0.002)], 28)
                c = SC_(ORDITO) * 0.85
                solido(LG, f"fianco_rotolo_{nome}_{s}", bm, 0, lambda P, N, k, c=c: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * np.sin(np.hypot(P[:, 0], P[:, 1]) * 900))[:, None],
                       m_fibra, posa=lambda P, y=y, z=z, s=s: ruota(P, "y", math.pi / 2) + [X_T + s * WT_ / 2 - (0.004 if s > 0 else 0), y, z])
        # arresto dei subbi: ruota a denti con l'arpione, leva nei fori, o corda avvolta
        for nome, y, z in (("tessuto", Y_T, Z_T), ("ordito", Y_O, Z_O)):
            xa = x1 + 0.1
            if arresto == "ruota_a_denti_e_arpione":
                nd = 12; pts = []
                for k in range(nd * 2):
                    a = math.pi * k / nd; rd = 0.13 if k % 2 == 0 else 0.105
                    pts.append((rd * math.cos(a), rd * math.sin(a)))
                W(f"ruota_a_denti_{nome}", LG.prisma(pts, -0.02, 0.02), 2, posa=lambda P, y=y, z=z: ruota(P, "y", math.pi / 2) + [xa, y, z], voxel=0.004)
                asta(f"arpione_{nome}", (xa, y + 0.32, z + 0.18), (xa, y + 0.02, z + 0.13), 0.025, 0.035)
            elif arresto == "leva_nei_fori":
                tondo(f"leva_{nome}", (xa, y, z), (xa, y - 0.05, z + 0.5), 0.018, 8, lucido=0.8)
                W(f"mozzo_{nome}", LG.tornio([(0, 0.085), (0.07, 0.085)], 12), 2, posa=lambda P, y=y, z=z: ruota(P, "y", math.pi / 2) + [xa - 0.04, y, z])
            else:
                filo(f"corda_{nome}", [[xa - 0.03, y + 0.06 * math.sin(a), z + 0.06 * math.cos(a)] for a in np.linspace(0, 9, 30)] + [[xa - 0.03, y + 0.3, 0.14]], 0.006, TINTE["spago"])
        # ordito: dalla traversa posteriore alle bacchette (falda unica), poi le due falde del passo fino alla linea del tessuto
        rgb_w, al_w = fili_img(WT_, 8, righe=(0.03, SECONDO) if disegno in ("righe_colorate", "quadri") else None, seme=SEME + 13)
        AP = 0.028                                                        # mezza apertura del passo ai licci
        def falda(nome, pts_yz):
            """Falda d'ordito per i punti (y, z) dati lungo il percorso (spezzata), larga WT_."""
            pts = np.array(pts_yz, float); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; t = seg / seg[-1]
            def ps(u, v):
                yy = np.interp(v, t, pts[:, 0]); zz = np.interp(v, t, pts[:, 1]); return np.stack([X_T - WT_ / 2 + u * WT_, yy, zz], -1)
            return telo(nome, rgb_w, ps, 4, max(4, len(pts) * 3), al_w)
        falda("ordito_dietro", [(Y_O, Z_O + RO0 + rot_o), (Y_B + 0.02, HP + 0.04), (Y_INV, HP + 0.005)])
        falda("ordito_sopra", [(Y_INV, HP + 0.005), (Y_H, HP + AP), (Y_REED, HP + 0.012), (Y_FELL, HP + 0.001)])
        falda("ordito_sotto", [(Y_INV, HP - 0.005), (Y_H, HP - AP), (Y_REED, HP - 0.012), (Y_FELL, HP - 0.001)])
        # bacchette d'invergatura (due, l'ordito incrociato fra loro)
        for k, dz in enumerate((0.012, -0.012)):
            tondo(f"bacchetta_d_invergatura_{k}", (X_T - WT_ / 2 - 0.06, Y_INV + (k - 0.5) * 0.07, HP + dz), (X_T + WT_ / 2 + 0.06, Y_INV + (k - 0.5) * 0.07, HP + dz), 0.009, 8)
        # tessuto: dalla linea del tessuto al petto, giù fino al rotolo
        img_t = tessuto_img(WT_, (Y_FELL - Y_F) + 0.4, seme=SEME + 14)
        pts = np.array([(Y_FELL, HP + 0.0005), (Y_F - 0.02, HP + 0.04), (Y_F - 0.07, HP), (Y_F - 0.05, HP - 0.06), (Y_T - RT0 - rot_t, Z_T)])
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; tt = seg / seg[-1]
        telo("tessuto_sul_telaio", img_t, lambda u, v: np.stack([X_T - WT_ / 2 + u * WT_, np.interp(v, tt, pts[:, 0]), np.interp(v, tt, pts[:, 1])], -1), 6, 20)
        # licci: per ogni liccio due stecche e le maglie (velo di fili verticali); metà su e metà giù (il passo aperto)
        HL = 0.3
        rgb_l, al_l = fili_img(WT_ + 0.04, 6, passo=PASSO * 1.6, col=TINTE["lino_crudo"], spessore=0.35, seme=SEME + 15)
        if "licci_rattoppati_con_spago" in segni:                          # maglie rifatte con spago più scuro, a tratti
            n_ = rgb_l.shape[0]; for_ = (np.arange(n_) // 40) % 7 == 3; rgb_l[for_] *= 0.55
        for i in range(NL):
            yl = Y_H + (i - (NL - 1) / 2) * 0.045; dz = AP * (1 if i % 2 == 0 else -1)
            zb, zt = HP - HL / 2 + dz, HP + HL / 2 + dz
            for nome, z in (("sotto", zb), ("sopra", zt)):
                tondo(f"liccio_{i}_stecca_{nome}", (X_T - WT_ / 2 - 0.07, yl, z), (X_T + WT_ / 2 + 0.07, yl, z), 0.011, 8)
            telo(f"liccio_{i}_maglie", rgb_l, lambda u, v, yl=yl, zb=zb, zt=zt: np.stack([X_T - WT_ / 2 - 0.02 + u * (WT_ + 0.04), np.full(u.shape, yl), zb + v * (zt - zb)], -1), 4, 4, al_l)
        # sospensione dei licci
        ZT_ = HC + 0.04 - 0.05
        xs_ = [X_T - WT_ / 2 + 0.15, X_T + WT_ / 2 - 0.15] if not LARGO2 else [X_T - WT_ / 2 + 0.2, X_T, X_T + WT_ / 2 - 0.2]
        for xs in xs_:
            for p in range(max(1, NL // 2)):
                ya = Y_H + (2 * p - (NL - 1) / 2 + 0.5) * 0.045; yb_ = ya - 0.0225; yc_ = ya + 0.0225
                ycoppia = (Y_H + (2 * p - (NL - 1) / 2) * 0.045, Y_H + (2 * p + 1 - (NL - 1) / 2) * 0.045)
                if sospensione == "carrucole_sul_castello":
                    zc = HP + HL / 2 + 0.25
                    filo(f"cordino_carrucola_{xs:.2f}_{p}", [[xs, ya, ZT_], [xs, ya, zc + 0.05]], 0.003, TINTE["spago"])
                    W(f"carrucola_{xs:.2f}_{p}", LG.tornio([(-0.012, 0.03), (-0.008, 0.038), (0.008, 0.038), (0.012, 0.03)], 16), 2,
                      posa=lambda P, xs=xs, ya=ya, zc=zc: ruota(P, "y", math.pi / 2) + [xs, ya, zc], voxel=0.003)
                    for q, yq in enumerate(ycoppia):
                        i_ = 2 * p + q
                        if i_ >= NL: continue
                        zt_l = HP + HL / 2 + AP * (1 if i_ % 2 == 0 else -1)
                        filo(f"corda_liccio_{xs:.2f}_{i_}", [[xs, ya + (q - 0.5) * 0.07, zc], [xs, yq, zt_l + 0.01]], 0.0022, TINTE["spago"])
                elif sospensione == "rullo_a_bilanciere":
                    zc = HP + HL / 2 + 0.3
                    for q, yq in enumerate(ycoppia):
                        i_ = 2 * p + q
                        if i_ >= NL: continue
                        zt_l = HP + HL / 2 + AP * (1 if i_ % 2 == 0 else -1)
                        filo(f"corda_liccio_{xs:.2f}_{i_}", [[xs, yq, zc - 0.03], [xs, yq, zt_l + 0.01]], 0.0022, TINTE["spago"])
                else:
                    zc = HC - 0.1
                    for q, yq in enumerate(ycoppia):
                        i_ = 2 * p + q
                        if i_ >= NL: continue
                        zt_l = HP + HL / 2 + AP * (1 if i_ % 2 == 0 else -1)
                        filo(f"corda_liccio_{xs:.2f}_{i_}", [[xs, yq, zc - 0.05 + (0.04 if i_ % 2 else -0.04)], [xs, yq, zt_l + 0.01]], 0.0022, TINTE["spago"])
        if sospensione == "rullo_a_bilanciere":
            zc = HP + HL / 2 + 0.3
            tondo("rullo_dei_licci", (X_T - WT_ / 2 - 0.05, Y_H, zc), (X_T + WT_ / 2 + 0.05, Y_H, zc), 0.035, 12)
            for s in (-1, 1):
                xb = X_T + s * (WT_ / 2 + 0.05)
                asta(f"staffa_del_rullo_{s}", (xb, Y_H + 0.02, HC), (xb, Y_H, zc - 0.02), 0.03, 0.03)
        elif sospensione == "leve_in_alto":
            for p in range(max(1, NL // 2)):
                ya = Y_H + (2 * p - (NL - 1) / 2 + 0.5) * 0.045
                asta(f"leva_dei_licci_{p}", (X_T - WT_ / 2 - 0.08, ya, HC - 0.1), (X_T + WT_ / 2 + 0.08, ya, HC - 0.1), 0.03, 0.05)
                for s in (-1, 1):
                    filo(f"appiglio_leva_{p}_{s}", [[X_T + s * (WT_ / 2 + 0.04), ya, HC - 0.075], [X_T + s * (WT_ / 2 + 0.04), Y_H + 0.02, HC - 0.01]], 0.003, TINTE["spago"])
        # pedali: incernierati dietro su un tondo a terra, legati alla stecca di sotto del liccio
        Y_CERN = Y_H + 0.45
        tondo("cerniera_dei_pedali", (X_T - 0.35, Y_CERN, 0.05), (X_T + 0.35, Y_CERN, 0.05), 0.025, 10)
        np_ = NL * (2 if LARGO2 else 1)
        for k in range(np_):
            xp = X_T + (k - (np_ - 1) / 2) * (0.12 if not LARGO2 else 0.16)
            giu = (k % NL) % 2 == 1                                          # i pedali dei licci giù sono premuti
            zf = 0.04 if giu else 0.13
            asta(f"pedale_{k}", (xp, Y_CERN, 0.05), (xp, Y_F - 0.05, zf), 0.05, 0.025, lucido=0.6)
            i_ = k % NL; yl = Y_H + (i_ - (NL - 1) / 2) * 0.045; zb = HP - HL / 2 + AP * (1 if i_ % 2 == 0 else -1)
            t_ = (yl - Y_CERN) / (Y_F - 0.05 - Y_CERN); zp = 0.05 + (zf - 0.05) * t_
            filo(f"corda_pedale_{k}", [[xp, yl, zp + 0.012], [X_T + (xp - X_T) * 0.9, yl, zb - 0.01]], 0.0025, TINTE["spago"])
        # cassa battente: banco (sotto), pettine (velo di lamelle), cappello col manico; spade fino al perno
        xa_, xb_ = X_T - WT_ / 2 - 0.05, X_T + WT_ / 2 + 0.05
        zr = HP - 0.07
        asta("cassa_banco", (xa_, Y_REED + 0.01, zr), (xb_, Y_REED + 0.01, zr), 0.07, 0.06, lucido=0.7)
        asta("cassa_cappello", (xa_, Y_REED, HP + 0.085), (xb_, Y_REED, HP + 0.085), 0.045, 0.05, lucido=1.0)
        rgb_p, al_p = fili_img(WT_ + 0.06, 6, passo=PASSO * 2, col=TINTE["canna"], spessore=0.45, seme=SEME + 16)
        telo("pettine", rgb_p, lambda u, v: np.stack([xa_ + 0.02 + u * (WT_ + 0.06), np.full(u.shape, Y_REED), zr + 0.03 + v * (HP + 0.06 - zr - 0.03)], -1), 4, 2, al_p)
        for s, xs in ((-1, xa_ - 0.02), (1, xb_ + 0.02)):
            if cassa == "cassa_appesa_in_alto":
                asta(f"spada_della_cassa_{s}", (xs, Y_REED, zr - 0.04), (xs, Y_REED + 0.08, HC - 0.06), 0.06, 0.022)
                ferro(f"perno_della_cassa_{s}", tubo([[xs - 0.05, Y_REED + 0.08, HC - 0.06], [xs + 0.05, Y_REED + 0.08, HC - 0.06]], 0.008, 8))
            else:
                asta(f"spada_della_cassa_{s}", (xs, Y_REED, HP + 0.1), (xs, Y_REED + 0.12, 0.15), 0.06, 0.025)
                ferro(f"perno_della_cassa_{s}", tubo([[xs - 0.05, Y_REED + 0.12, 0.15], [xs + 0.05, Y_REED + 0.12, 0.15]], 0.008, 8))
        if cassa == "cassa_appesa_in_alto":
            asta("trave_del_perno", (x0 - 0.06, Y_REED + 0.08, HC - 0.02), (x1 + 0.06, Y_REED + 0.08, HC - 0.02), 0.07, 0.06)
        # sedile del tessitore
        if sedile == "panca_incastrata":
            for s, x in ((-1, x0), (1, x1)):
                asta(f"braccio_della_panca_{s}", (x, Y_F + 0.04, 0.5), (x, Y_F - 0.55, 0.5), 0.06, 0.08)
                asta(f"gamba_della_panca_{s}", (x, Y_F - 0.5, 0.0), (x, Y_F - 0.5, 0.48), 0.06, 0.06)
            W("asse_della_panca", trave(WF + 0.12, 0.28, 0.045, centrata=True), 0, posa=posa_rt(0, (X_T, Y_F - 0.42, 0.56)), lucido=1.0)
        elif sedile == "sgabello":
            ys = Y_F - 0.45
            W("sgabello_piano", LG.cilindro(0.17, -0.02, 0.02, 20), 2, posa=posa_rt(0, (X_T, ys, 0.58)), lucido=0.8)
            for k in range(3):
                a = 2 * math.pi * k / 3 + 0.3
                tondo(f"sgabello_gamba_{k}", (X_T + 0.11 * math.cos(a), ys + 0.11 * math.sin(a), 0.57), (X_T + 0.22 * math.cos(a), ys + 0.22 * math.sin(a), 0.0), 0.018, 8)
        else:
            Lb = WF + 0.3; yb = Y_F - 0.45
            W("panca_asse", trave(Lb, 0.3, 0.05, centrata=True), 0, posa=posa_rt(0, (X_T, yb, 0.56)), lucido=1.0)
            for s in (-1, 1):
                for t in (-1, 1):
                    asta(f"panca_gamba_{s}_{t}", (X_T + s * (Lb / 2 - 0.12) + s * 0.05, yb + t * 0.16, 0.0), (X_T + s * (Lb / 2 - 0.12), yb + t * 0.1, 0.54), 0.05, 0.05)
        # cose sul telaio
        def navetta(nome, posa):
            """Navetta a barchetta: due punte, scavata in mezzo con la spola di filo dentro."""
            pts = [(0.17 * math.cos(a) * (1 if abs(math.cos(a)) < 0.98 else 1.0), 0.022 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
            W(nome, LG.prisma(pts, -0.014, 0.014), 0, posa=posa, voxel=0.003, lucido=1.0,
              locale=lambda P, N: np.c_[P[:, 0], P[:, 1], P[:, 2] - 0.012 * (np.abs(P[:, 0]) < 0.07) * (P[:, 2] > 0.008) * (np.abs(P[:, 1]) < 0.012)])
            c = SC_(TINTE[g_f.choice(["lana_bianca", "lino_crudo"])] if disegno != "quadri" else SECONDO)
            solido(LG, nome + "_spola", LG.tornio([(-0.06, 0.004), (-0.05, 0.011), (0.05, 0.011), (0.06, 0.004)], 10), 0,
                   lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * np.sin(P[:, 2] * 1500))[:, None], m_fibra,
                   posa=lambda P: posa(ruota(P, "y", math.pi / 2) + [0, 0, 0.004]))
        if "navetta_nel_passo" in sul_telaio:
            navetta("navetta_nel_passo", posa_rt(0, (X_T + rr.uniform(-0.2, 0.2) * WT_, (Y_FELL + Y_REED) / 2 + 0.03, HP - 0.006)))
        if "navette_sul_petto" in sul_telaio:
            for k in range(int(rr.integers(1, 3))):
                navetta(f"navetta_sul_petto_{k}", posa_rt(rr.normal(0, 0.06), (X_T + (k - 0.5) * 0.4 + rr.normal(0, 0.05), Y_F - 0.02, HP + 0.052)))
        if "tempiale" in sul_telaio:
            for s in (-1, 1):
                W(f"tempiale_{s}", trave(WT_ / 2 + 0.06, 0.03, 0.012, x0=-0.0), 0, posa=lambda P, s=s: (P if s > 0 else P * [-1, 1, 1]) + [X_T - s * 0.06, Y_FELL - 0.04, HP + 0.008], voxel=0.003)
        if "forbici_appese" in sul_telaio:
            xs = x1 + 0.06; ys = Y_F; zs = HP + 0.35
            filo("forbici_cordino", [[xs, ys - 0.05, zs + 0.15], [xs + 0.01, ys - 0.06, zs + 0.02]], 0.0025, TINTE["spago"])
            for s in (-1, 1):                                                 # forbici a molla: due lame unite da un arco
                ferro(f"forbici_lama_{s}", LG.prisma([(0, -0.004), (0.12, -0.002 + s * 0.006), (0.12, 0.002 + s * 0.006), (0, 0.004)], -0.0015, 0.0015),
                      posa=lambda P, s=s: ruota(ruota(P, "y", math.pi / 2), "x", s * 0.08) + [xs + 0.01, ys - 0.06 + s * 0.006, zs - 0.11])
            ferro("forbici_molla", tubo([[xs + 0.01, ys - 0.066 + 0.008 * math.cos(a), zs + 0.015 + 0.02 * math.sin(a)] for a in np.linspace(-0.2, math.pi + 0.2, 12)], 0.0025, 6))
        if "lucerna_appesa" in sul_telaio:
            xs = x0 - 0.06; zs = HP + 0.5
            ferro("lucerna_gancio", tubo([[xs, Y_F, zs + 0.2], [xs - 0.02, Y_F - 0.02, zs + 0.05], [xs - 0.02, Y_F - 0.05, zs]], 0.003, 6))
            solido(LG, "lucerna", LG.tornio([(0, 0.0), (0.01, 0.04), (0.03, 0.045), (0.035, 0.03)], 16), 0.003, lambda P, N, k: np.repeat(SC_(TINTE["coccio"])[None], len(P), 0) * (0.8 + 0.2 * LG.rumore(P, 30, 3, 9))[:, None],
                   m_coccio, posa=posa_rt(0, (xs - 0.02, Y_F - 0.05, zs - 0.035)))
        if "filo_rotto_annodato" in segni:
            for k in range(int(rr.integers(1, 4))):
                xk = X_T + rr.uniform(-0.45, 0.45) * WT_; yk = rr.uniform(Y_H + 0.05, Y_INV)
                filo(f"filo_rotto_{k}", [[xk, yk, HP], [xk + 0.01, yk - 0.02, HP - 0.06], [xk + 0.02 * rr.normal(), yk - 0.05, HP - 0.13 - 0.1 * rr.random()]], 0.0012)
        ALTO_T = HC + 0.1; AG_T = {"x0": round(x0, 3), "x1": round(x1, 3), "y_davanti": round(Y_F - 0.6, 3), "y_dietro": round(Y_B, 3), "petto_z": round(HP, 3)}

    # ================================================================== TELAIO VERTICALE A PESI
    else:
        x0, x1 = X_T - WF / 2, X_T + WF / 2
        INCL = math.radians(rr.uniform(12, 18)); HR = 2.2
        piede_y = -HR * math.sin(INCL) - 0.08
        POSTI.append((X_T, piede_y, WF / 2 + 0.3)); POSTI.append((X_T, piede_y - 0.6, 0.4))
        def lungo(t, dy=0.0):   # punto sul ritto alla quota t (0 piede, 1 cima), dy davanti (verso chi guarda) al ritto
            return np.array([0.0, piede_y + t * HR * math.sin(INCL) - dy * math.cos(INCL), t * HR * math.cos(INCL) + dy * math.sin(INCL)])
        for nome, x in (("sx", x0), ("dx", x1)):
            a, b = lungo(0) + [x, 0, 0], lungo(1) + [x, 0, 0]
            asta(f"ritto_{nome}", a, b, 0.1, 0.12)
            # forcella per la bacchetta dei licci (sporge davanti a metà ritto)
            f0 = lungo(0.58) + [x, 0, 0]
            asta(f"forcella_{nome}", f0, f0 + [0, -0.3, 0.02], 0.05, 0.05)
        top = lungo(0.97, 0.0)
        tondo("subbio_in_alto", top + [x0 - 0.15, 0, 0], top + [x1 + 0.15, 0, 0], 0.055, 12, lucido=0.5)
        rot_t = {"appena_ordita": 0.005, "a_meta": 0.03, "quasi_finita": 0.06}[tela]
        Z_FELL = top[2] - {"appena_ordita": 0.2, "a_meta": 0.55, "quasi_finita": 0.95}[tela]
        if arresto == "leva_nei_fori" or True:
            tondo("leva_del_subbio", top + [x1 + 0.16, 0, 0], top + [x1 + 0.16, -0.05, -0.45], 0.016, 8, lucido=0.8)
        # bacchetta dei licci sulle forcelle e bacchetta del passo più in basso fra le due falde
        fz = lungo(0.58)
        y_l = fz[1] - 0.26; z_l = fz[2] + 0.02
        tondo("bacchetta_dei_licci", (x0 - 0.12, y_l, z_l), (x1 + 0.12, y_l, z_l), 0.02, 10)
        for k in range(1, NL - 1):                                        # licci in più per la saia: bacchette appoggiate sopra
            tondo(f"bacchetta_dei_licci_{k}", (x0 - 0.12, y_l - 0.04 * k, z_l + 0.04 * k), (x1 + 0.12, y_l - 0.04 * k, z_l + 0.04 * k), 0.018, 10)
        zs = lungo(0.32)[2]; ys_ = lungo(0.32)[1] - 0.03
        tondo("bacchetta_del_passo", (x0 + 0.02, ys_, zs), (x1 - 0.02, ys_, zs), 0.035, 12)
        # tessuto dall'alto alla linea del tessuto (sul piano dei ritti), rotolo sul subbio
        def sul_piano(u, z, dy=0.0):
            u = np.asarray(u, float); z = np.zeros_like(u) + z; dy = np.zeros_like(u) + dy
            t = z / (HR * math.cos(INCL))
            return np.stack([X_T - WT_ / 2 + u * WT_, piede_y + t * HR * math.sin(INCL) - dy, z], -1)
        telo("tessuto_sul_telaio", tessuto_img(WT_, top[2] - Z_FELL, seme=SEME + 14), lambda u, v: sul_piano(u, Z_FELL + v * (top[2] - 0.06 - Z_FELL), 0.012), 6, 12)
        if rot_t > 0.006:
            telo("rotolo_di_tessuto", tessuto_img(WT_, 2 * math.pi * (0.055 + rot_t), seme=SEME + 11),
                 lambda u, v: np.stack([X_T - WT_ / 2 + u * WT_, top[1] + (0.055 + rot_t) * np.sin(v * 2 * math.pi), top[2] + (0.055 + rot_t) * np.cos(v * 2 * math.pi)], -1), 6, 28)
        # ordito: due falde dalla linea del tessuto ai pesi; i fili si raccolgono a fasci sopra ogni peso
        NP = max(6, min(NPESI // 2, int(WT_ / 0.13))); z_pesi = 0.4         # pesi larghi 9-13 cm: non più di uno ogni 13 cm per fila
        def falda_pesi(nome, dy_alto, dy_basso, file_off):
            px = PASSO / 3; nu = int(WT_ / px); nv = 160
            u = np.arange(nu) * px; rgb = np.zeros((nu, nv, 3)); al = np.zeros((nu, nv))
            nfili = int(WT_ / PASSO); xf = (np.arange(nfili) + 0.5) * PASSO
            fascio = np.minimum((xf / WT_ * NP).astype(int), NP - 1); cx = (fascio + 0.5 + file_off) / NP * WT_
            for j in range(nv):
                t = j / (nv - 1); w = t ** 2.2                             # in alto (t=0) fili distesi, in basso stretti al fascio
                xs = xf * (1 - w) + cx * w + 0.0004 * np.sin(xf * 3000 + j * 0.1) * t
                ix = np.clip((xs / px).astype(int), 0, nu - 1)
                al[ix, nv - 1 - j] = 1; rgb[ix, nv - 1 - j] = SC_(ORDITO) * (0.85 + 0.15 * np.sin(xf * 977))[:, None]
            al = np.maximum(al, np.roll(al, 1, 0)); rgb = np.maximum(rgb, np.roll(rgb, 1, 0))
            def ps(uu, vv):
                z = z_pesi + 0.05 + vv * (Z_FELL - z_pesi - 0.05)
                d = dy_basso + (dy_alto - dy_basso) * vv
                return sul_piano(uu, z, d)
            telo(nome, rgb, ps, 4, 12, al)
            return cx
        cx_av = falda_pesi("ordito_davanti", 0.0, 0.1, 0.0)
        cx_di = falda_pesi("ordito_dietro", 0.0, -0.06, 0.5)
        # maglie dei licci: dalla bacchetta alle falde davanti (fili radi)
        rgb_l, al_l = fili_img(WT_, 4, passo=PASSO * 2.5, col=TINTE["lino_crudo"], spessore=0.3, seme=SEME + 15)
        telo("maglie_dei_licci", rgb_l, lambda u, v: np.stack([X_T - WT_ / 2 + u * WT_, y_l + (sul_piano(u, z_l - 0.08)[..., 1] - y_l) * v, z_l - 0.01 - 0.07 * v], -1), 4, 2, al_l)
        # pesi d'argilla a ciambella, ognuno appeso al suo fascio con un cappio
        gp = np.random.default_rng(SEME + 17)
        for fila, cxs, dy in (("davanti", cx_av, 0.1), ("dietro", cx_di, -0.06)):
            for k in range(NP):
                cxk = np.unique(cxs)[k] if k < len(np.unique(cxs)) else None
                if cxk is None: continue
                p = sul_piano(cxk / WT_, z_pesi - (0.09 if fila == "dietro" else 0.0) - 0.03 * (k % 2), dy).ravel(); r_ = gp.uniform(0.042, 0.058)
                bm = LG.tornio([(-0.022, r_ * 0.4), (-0.03, r_ * 0.75), (-0.02, r_), (0.02, r_), (0.03, r_ * 0.75), (0.022, r_ * 0.4)], 20)
                cc = SC_(TINTE["coccio"]) * gp.uniform(0.7, 1.05)
                solido(LG, f"peso_{fila}_{k}", bm, 0.004, lambda P, N, kk, cc=cc: np.repeat(cc[None], len(P), 0) * (0.8 + 0.2 * LG.rumore(P, 25, 3, k))[:, None] * (1 - 0.25 * np.clip(kk * 6, 0, 1))[:, None],
                       m_coccio, posa=lambda P, p=p, k=k: ruota(ruota(P, "x", math.pi / 2), "z", gp.normal(0, 0.3)) + p - [0, 0, r_ + 0.01])
                filo(f"cappio_{fila}_{k}", [p + [0, 0, 0.06], p + [0, 0, 0.0], p - [0, 0, 0.02]], 0.002, TINTE["spago"])
        # la spada da tessitura appoggiata a un ritto (al posto della cassa)
        a = lungo(0) + [x1 + 0.12, -0.25, 0]
        W("spada_da_tessitura", LG.prisma([(0, -0.025), (0.75, -0.02), (0.8, 0.0), (0.75, 0.02), (0, 0.025)], -0.006, 0.006), 0,
          posa=lambda P: ruota(ruota(P, "y", -math.pi / 2 + 0.25), "z", 0.2) + a, voxel=0.003, lucido=1.0)
        ALTO_T = HR; AG_T = {"x0": round(x0, 3), "x1": round(x1, 3), "y_davanti": round(piede_y - 0.6, 3), "y_dietro": 0.0, "appoggiato_al_muro": True}
        if "navette_sul_petto" in sul_telaio or "navetta_nel_passo" in sul_telaio:   # spole e gomitoli sulla bacchetta del passo
            for k in range(2):
                c = SC_(ORDITO)
                solido(LG, f"spola_{k}", LG.tornio([(-0.1, 0.004), (-0.08, 0.02), (0.08, 0.02), (0.1, 0.004)], 12), 0,
                       lambda P, N, kk: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * np.sin(P[:, 2] * 1400))[:, None], m_fibra,
                       posa=lambda P, k=k: ruota(P, "y", math.pi / 2) + [X_T - 0.3 + 0.5 * k, ys_ - 0.03, zs + 0.05])

    # ================================================================== ATTORNO
    def ruota_bm(Rr, n_raggi, seme, larga=0.05):
        """Ruota da filare: mozzo tornito, raggi torniti, cerchione a fascia sottile (legno curvato) con la giunta a palella."""
        out = []
        out.append(("mozzo", LG.tornio([(-0.06, 0.03), (-0.04, 0.045), (0.04, 0.045), (0.06, 0.03)], 16), 2))
        for k in range(n_raggi):
            a = 2 * math.pi * k / n_raggi
            bm = LG.tornio([(0.04, 0.011), (Rr * 0.5, 0.009), (Rr - 0.01, 0.008)], 8)
            out.append((f"raggio_{k}", bm, a))
        return out
    def anello_bm(r0, r1, z0, z1, lati=64):
        """Cerchione: anello a sezione rettangolare chiuso (senza tappi, che lo riempirebbero come un disco)."""
        bm = bmesh.new(); prof = [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
        V = [[bm.verts.new((r * math.cos(2 * math.pi * k / lati), r * math.sin(2 * math.pi * k / lati), z)) for (r, z) in prof] for k in range(lati)]
        for k in range(lati):
            A, B = V[k], V[(k + 1) % lati]
            for j in range(4): bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    def filatoio(xc, yc, ang, Rr=None, nome="filatoio"):
        """Ruota grande: panca su tre gambe, ritto con la ruota a un capo, testa del fuso all'altro, cinghia di corda."""
        Rr = Rr or rr.uniform(0.4, 0.55); Lb = 1.26; zb = 0.55; zr = zb + Rr + 0.12
        ps0 = lambda P: ruota(P, "z", ang) + [xc, yc, 0]
        W(f"{nome}_panca", trave(Lb, 0.18, 0.05, centrata=True), 0, posa=lambda P: ps0(P + [0, 0, zb]), lucido=0.4)
        for k, (dx, dy) in enumerate(((-Lb / 2 + 0.1, 0.0), (Lb / 2 - 0.1, -0.06), (Lb / 2 - 0.1, 0.06))):
            a, b = np.array([dx * 1.08, dy * 3.5 if k else 0.0, 0.0]), np.array([dx, dy, zb - 0.02])
            bm = LG.tornio([(0, 0.018), (np.linalg.norm(b - a), 0.016)], 8); d = b - a
            yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
            W(f"{nome}_gamba_{k}", bm, 2, posa=lambda P, a=a, yaw=yaw, pit=pit: ps0(ruota(ruota(ruota(P, "y", math.pi / 2), "y", -pit), "z", yaw) + a))
        xr = -Lb / 2 + 0.14
        W(f"{nome}_ritto", trave(zr - zb + 0.06, 0.07, 0.06), 0, posa=lambda P: ps0(ruota(P, "y", -math.pi / 2) + [xr, 0.0, zb]))
        ferro(f"{nome}_asse", tubo([[xr, -0.04, zr], [xr, 0.1, zr]], 0.008, 8), posa=ps0)
        # la ruota gira nel piano x-z della panca (asse lungo y locale), a lato del ritto
        yR = 0.07
        rot = lambda P: ruota(P, "x", math.pi / 2)                       # z locale -> y
        for nm, bm, a in ruota_bm(Rr, 12, SEME + 31):
            if nm == "mozzo": W(f"{nome}_{nm}", bm, 2, posa=lambda P: ps0(rot(P) + [xr, yR, zr]))
            else: W(f"{nome}_{nm}", bm, 2, posa=lambda P, a=a: ps0(ruota(ruota(P, "y", math.pi / 2), "y", -a) + [xr, yR, zr]), voxel=0.003)
        anello = anello_bm(Rr - 0.012, Rr, -0.03, 0.03, 72)
        W(f"{nome}_cerchione", anello, 2, posa=lambda P: ps0(rot(P) + [xr, yR, zr]), voxel=0.003, lucido=0.5)
        # testa del fuso: ritto basso (madre) con le due orecchie di cuoio e il fuso di ferro con la carrucola
        xm = Lb / 2 - 0.12; zm = zb + 0.22
        W(f"{nome}_madre", trave(0.22, 0.06, 0.06), 0, posa=lambda P: ps0(ruota(P, "y", -math.pi / 2) + [xm, 0.0, zb]))
        ferro(f"{nome}_fuso", tubo([[xm - 0.04, yR, zm], [xm + 0.24, yR, zm]], 0.0035, 6), posa=ps0)
        W(f"{nome}_carrucola", LG.tornio([(-0.01, 0.018), (-0.006, 0.026), (0.006, 0.026), (0.01, 0.018)], 14), 2, posa=lambda P: ps0(ruota(P, "y", math.pi / 2) + [xm + 0.02, yR, zm]), voxel=0.003)
        c = SC_(ORDITO)
        solido(LG, f"{nome}_spola_sul_fuso", LG.tornio([(0, 0.004), (0.03, 0.022), (0.09, 0.026), (0.15, 0.006)], 14), 0,
               lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * np.sin(P[:, 2] * 1300 + np.arctan2(P[:, 1], P[:, 0])))[:, None], m_fibra,
               posa=lambda P: ps0(ruota(P, "y", math.pi / 2) + [xm + 0.06, yR, zm]))
        # cinghia: corda chiusa dal cerchione alla carrucola (tangenti sopra e sotto)
        pts = [[xr + Rr * math.cos(a), yR, zr + Rr * math.sin(a)] for a in np.linspace(math.radians(85), math.radians(-85), 30)]
        pts += [[xm + 0.02, yR, zm - 0.025], [xm + 0.045, yR, zm], [xm + 0.02, yR, zm + 0.025]]
        pts += [pts[0]]
        filo(f"{nome}_cinghia", pts, 0.003, TINTE["spago"])
        # filo che va dalla punta del fuso alla mano (cade a terra lento) e la bacchetta per girare la ruota appoggiata
        filo(f"{nome}_filo_libero", [[xm + 0.22, yR, zm], [xm + 0.5, yR - 0.1, zm - 0.2], [xm + 0.62, yR - 0.15, 0.02]], 0.0012)
        POSTI.append((xc, yc, 0.75))
        return Lb
    def arcolaio(xc, yc):
        """Aspo a croce girevole sul suo piede, con la matassa tesa sui pioli e il filo che va al gomitolo."""
        Hm = rr.uniform(0.85, 1.05); Rb = rr.uniform(0.3, 0.38); POSTI.append((xc, yc, 0.42))
        for k in range(2):
            W(f"arcolaio_piede_{k}", trave(0.55, 0.06, 0.045, centrata=True), 0, posa=posa_rt(k * math.pi / 2 + 0.3, (xc, yc, 0.022 + 0.045 * k)))
        W("arcolaio_fusto", LG.tornio([(0.06, 0.03), (0.15, 0.025), (0.4, 0.022), (0.42, 0.028), (0.44, 0.022), (Hm, 0.02)], 12), 2, posa=posa_rt(0, (xc, yc, 0)))
        a0 = rr.uniform(0, math.pi)
        for k in range(2):
            W(f"arcolaio_braccio_{k}", trave(2 * Rb + 0.06, 0.035, 0.022, centrata=True), 0, posa=posa_rt(a0 + k * math.pi / 2, (xc, yc, Hm + 0.012 + 0.022 * k)))
        for k in range(4):
            a = a0 + k * math.pi / 2; px, py = xc + Rb * math.cos(a), yc + Rb * math.sin(a)
            W(f"arcolaio_piolo_{k}", LG.tornio([(0, 0.011), (0.14, 0.009)], 8), 2, posa=posa_rt(0, (px, py, Hm + 0.03)), voxel=0.003)
        # matassa: anello di filo a sezione schiacciata attorno ai pioli (forma a cuscino tra un piolo e l'altro)
        c = SC_(ORDITO); n = 96; pts = []
        for i in range(n + 1):
            a = a0 + 2 * math.pi * i / n; r_ = Rb + 0.012 - 0.02 * abs(math.sin(2 * (a - a0)))
            pts.append([xc + r_ * math.cos(a), yc + r_ * math.sin(a), Hm + 0.09])
        bm = bmesh.new()
        for j, dz in enumerate(np.linspace(-0.035, 0.035, 5)):
            t = tubo([[p[0], p[1], p[2] + dz] for p in pts], 0.007, 6); me_ = bpy.data.meshes.new("_m"); t.to_mesh(me_); t.free(); bm.from_mesh(me_); bpy.data.meshes.remove(me_)
        solido(LG, "arcolaio_matassa", bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 90, 3, 4))[:, None], m_fibra)
        g = posto_libero(0.12, (xc - 0.7, xc + 0.7), (yc - 0.7, yc - 0.2))
        if g:
            gomitolo("gomitolo_dell_arcolaio", g[0], g[1], 0.07, ORDITO)
            filo("arcolaio_filo", [[xc + Rb * math.cos(a0), yc + Rb * math.sin(a0), Hm + 0.09], [g[0], g[1], 0.14]], 0.0012)
    def gomitolo(nome, x, y, r, col, z=None):
        """Gomitolo avvolto a mano: sfera coi giri di filo in rilievo e in colore (fasce incrociate)."""
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r); c = SC_(col)
        g = np.random.default_rng(sum(map(ord, nome))); d = g.normal(size=(3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        def giri(P):
            u = P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-9)
            return np.max([np.sin(np.arcsin(np.clip(u @ d[k], -1, 1)) * 60) * (np.abs(u @ d[(k + 1) % 3]) > 0.3) for k in range(3)], 0)
        solido(LG, nome, bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.8 + 0.2 * giri(P))[:, None], m_fibra,
               posa=posa_rt(g.uniform(0, 6), (x, y, (r * 0.92) if z is None else z)), locale=lambda P, N: P + N * (0.0015 * giri(P))[:, None])
    def conocchia(xc, yc, appoggio_y=None):
        """Conocchia: bastone tornito con la pennecchia di lino (lunga, liscia, legata a spirale) o di lana (gonfia)."""
        Lc = rr.uniform(1.0, 1.2); lino = filato == "lino"
        tilt = 0.18 if appoggio_y is not None else 0.0
        ps = lambda P: ruota(P, "x", tilt) + [xc, yc, 0.0]
        W("conocchia_bastone", LG.tornio([(0, 0.012), (0.3, 0.016), (Lc * 0.7, 0.013), (Lc, 0.01)], 10), 2, posa=ps, voxel=0.003, lucido=0.8)
        c = SC_(TINTE["lino_pennecchio"] if lino else (TINTE["lana_bianca"] if filato != "lana_tinta" else ORDITO))
        hp, rp = (0.38, 0.06) if lino else (0.26, 0.09)
        prof = [(Lc - hp - 0.02 + hp * t, rp * math.sin(math.pi * t ** 0.8) ** 0.7 + 0.004) for t in np.linspace(0, 1, 16)]
        bm = LG.tornio(prof, 24)
        def loc(P, N):
            a = np.arctan2(P[:, 1], P[:, 0]); s = (np.sin(a * 9 + P[:, 2] * 40) if lino else LG.rumore(P, 30, 4, 7))
            return P + N * (0.004 * s)[:, None]
        solido(LG, "conocchia_pennecchio", bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.82 + 0.18 * (np.sin(np.arctan2(P[:, 1], P[:, 0]) * 9 + P[:, 2] * 40) if lino else LG.rumore(P, 40, 4, 8)))[:, None],
               m_fibra, posa=ps, locale=loc)
        # nastro a spirale che tiene la fibra
        pts = [[(rp * 0.85 * math.sin(math.pi * t ** 0.8) ** 0.7 + 0.008) * math.cos(t * 6 * math.pi), (rp * 0.85 * math.sin(math.pi * t ** 0.8) ** 0.7 + 0.008) * math.sin(t * 6 * math.pi), Lc - hp + hp * t]
               for t in np.linspace(0.1, 0.9, 60)]
        solido(LG, "conocchia_nastro", tubo(pts, 0.004, 5), 0, lambda P, N, k: np.repeat(SC_(TINTE["robbia"])[None], len(P), 0), m_fibra, posa=ps)
        POSTI.append((xc, yc, 0.2))
    def incannatoio(xc, yc, ang):
        """Incannatoio: ruotina su un cavalletto basso col fuso che carica la spola."""
        ps0 = lambda P: ruota(P, "z", ang) + [xc, yc, 0]; zb = 0.42; Rr = 0.24
        W("incannatoio_banco", trave(0.7, 0.16, 0.045, centrata=True), 0, posa=lambda P: ps0(P + [0, 0, zb]))
        for k, (dx, dy) in enumerate(((-0.28, -0.07), (-0.28, 0.07), (0.28, -0.07), (0.28, 0.07))):
            a, b = np.array([dx * 1.12, dy * 2, 0.0]), np.array([dx, dy, zb - 0.02]); d = b - a
            yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
            W(f"incannatoio_gamba_{k}", LG.tornio([(0, 0.016), (np.linalg.norm(d), 0.014)], 8), 2, posa=lambda P, a=a, yaw=yaw, pit=pit: ps0(ruota(ruota(ruota(P, "y", math.pi / 2), "y", -pit), "z", yaw) + a))
        xr = -0.2; zr = zb + Rr + 0.08
        W("incannatoio_ritto", trave(zr - zb + 0.04, 0.05, 0.05), 0, posa=lambda P: ps0(ruota(P, "y", -math.pi / 2) + [xr, -0.03, zb]))
        rot = lambda P: ruota(P, "x", math.pi / 2)
        for nm, bm, a in ruota_bm(Rr, 8, SEME + 41):
            if nm == "mozzo": W(f"incannatoio_{nm}", bm, 2, posa=lambda P: ps0(rot(P) * [0.6, 1, 0.6] + [xr, 0.03, zr]))
            else: W(f"incannatoio_{nm}", bm, 2, posa=lambda P, a=a: ps0(ruota(ruota(P, "y", math.pi / 2), "y", -a) + [xr, 0.03, zr]), voxel=0.003)
        W("incannatoio_cerchione", anello_bm(Rr - 0.01, Rr, -0.02, 0.02, 48), 2, posa=lambda P: ps0(rot(P) + [xr, 0.03, zr]), voxel=0.003)
        xm = 0.24; zm = zb + 0.14
        W("incannatoio_madre", trave(0.16, 0.05, 0.05), 0, posa=lambda P: ps0(ruota(P, "y", -math.pi / 2) + [xm, -0.03, zb]))
        ferro("incannatoio_fuso", tubo([[xm - 0.03, 0.03, zm], [xm + 0.18, 0.03, zm]], 0.003, 6), posa=ps0)
        c = SC_(ORDITO)
        solido(LG, "incannatoio_spola", LG.tornio([(0, 0.006), (0.02, 0.016), (0.08, 0.016), (0.1, 0.006)], 12), 0,
               lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * np.sin(P[:, 2] * 1500))[:, None], m_fibra, posa=lambda P: ps0(ruota(P, "y", math.pi / 2) + [xm + 0.05, 0.03, zm]))
        pts = [[xr + Rr * math.cos(a), 0.03, zr + Rr * math.sin(a)] for a in np.linspace(math.radians(80), math.radians(-80), 24)] + [[xm, 0.03, zm - 0.02], [xm + 0.02, 0.03, zm], [xm, 0.03, zm + 0.02]]
        filo("incannatoio_cinghia", pts + [pts[0]], 0.0025, TINTE["spago"])
        POSTI.append((xc, yc, 0.45))
    def orditoio(xc):
        """Orditoio a muro: due regoli coi pioli e il filo dell'ordito a zig-zag fra l'uno e l'altro."""
        Lw = 1.3; zs = [0.7 + 0.18 * k for k in range(6)]
        for s in (-1, 1):
            W(f"orditoio_regolo_{s}", trave(1.25, 0.06, 0.04), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [xc + s * Lw / 2, -0.03, 0.6])
            for k, z in enumerate(zs):
                W(f"orditoio_piolo_{s}_{k}", LG.tornio([(0, 0.01), (0.12, 0.01)], 8), 2, posa=lambda P, s=s, z=z: ruota(P, "x", math.pi / 2) + [xc + s * Lw / 2, -0.04, z], voxel=0.003)
        pts = []
        for k, z in enumerate(zs):
            s = -1 if k % 2 == 0 else 1
            pts += [[xc + s * Lw / 2, -0.1, z], [xc - s * Lw / 2, -0.1, z + 0.18 if k < len(zs) - 1 else z]]
        bm = bmesh.new()
        for j in range(6):
            t = tubo([[p[0], p[1] - 0.004 * j, p[2] + 0.003 * (j % 3)] for p in pts], 0.004, 5); me_ = bpy.data.meshes.new("_o"); t.to_mesh(me_); t.free(); bm.from_mesh(me_); bpy.data.meshes.remove(me_)
        c = SC_(ORDITO)
        solido(LG, "orditoio_fili", bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.9 + 0.1 * LG.rumore(P, 80, 2, 3))[:, None], m_fibra)
    def cesta(xc, yc):
        """Cesta di vimini con gomitoli e matasse attorcigliate."""
        rB, hB = rr.uniform(0.2, 0.26), rr.uniform(0.18, 0.24); POSTI.append((xc, yc, rB + 0.05))
        bm = bmesh.new(); an = []
        for zi in range(12):
            z = hB * zi / 11; r_ = rB * (0.82 + 0.18 * zi / 11)
            an.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / 48), r_ * math.sin(2 * math.pi * k / 48), z)) for k in range(48)])
        for A, B in zip(an[:-1], an[1:]):
            for k in range(48): bm.faces.new((A[k], A[(k + 1) % 48], B[(k + 1) % 48], B[k]))
        bm.faces.new(list(reversed(an[0])))
        o = solido(LG, "cesta", bm, 0, lambda P, N, k: np.where(((np.sin(np.arctan2(P[:, 1], P[:, 0]) * 24) * np.sin(P[:, 2] * 2 * math.pi / 0.03)) > 0)[:, None],
                                                              SC_(TINTE["vimini"]), SC_(TINTE["vimini"]) * 0.68), m_fibra, posa=posa_rt(0, (xc, yc, 0)))
        sd = o.modifiers.new("sp", "SOLIDIFY"); sd.thickness = 0.01; LG.applica(o)
        cols = [ORDITO, SECONDO, TINTE["lana_bianca"], TINTE["lana_bruna"]]
        for k in range(int(rr.integers(3, 6))):
            a = k * 2.1; r_ = 0.06 + 0.01 * rr.random()
            gomitolo(f"gomitolo_cesta_{k}", xc + (rB - 0.09) * math.cos(a) * (k > 0), yc + (rB - 0.09) * math.sin(a) * (k > 0), r_, cols[k % len(cols)] if filato == "lana_tinta" or k < 1 else ORDITO, z=hB - 0.03 + 0.03 * (k == 0))
        # matassa attorcigliata appoggiata sul bordo
        c = SC_(ORDITO); pts = [[xc + rB * 0.2 + 0.18 * t - 0.09, yc + 0.03 * math.sin(t * 6 * math.pi), hB + 0.03 + 0.01 * math.cos(t * 6 * math.pi)] for t in np.linspace(0, 1, 40)]
        bm = bmesh.new()
        for j in range(4):
            t = tubo([[p[0], p[1] + 0.012 * math.cos(j * 1.57 + i * 0.5), p[2] + 0.012 * math.sin(j * 1.57 + i * 0.5)] for i, p in enumerate(pts)], 0.008, 6)
            me_ = bpy.data.meshes.new("_t"); t.to_mesh(me_); t.free(); bm.from_mesh(me_); bpy.data.meshes.remove(me_)
        solido(LG, "matassa_attorcigliata", bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 70, 3, 2))[:, None], m_fibra)
    def panno_piegato(xc, yc):
        """Pezza di panno finito piegata: strati con la piega tonda da un lato e il tessuto in immagine."""
        Lp, Wp = rr.uniform(0.5, 0.65), rr.uniform(0.32, 0.4); n = int(rr.integers(3, 6)); hh = 0.022; POSTI.append((xc, yc, 0.4))
        img = tessuto_img(Lp, Wp + 0.1, seme=SEME + 51)
        for k in range(n):
            z0 = 0.01 + k * hh * 0.92
            telo(f"panno_strato_{k}", img, lambda u, v, z0=z0: np.stack([xc - Lp / 2 + u * Lp, yc - Wp / 2 + np.clip(v, 0, 0.92) / 0.92 * Wp + hh / 2 * np.sin(np.clip((v - 0.92) / 0.08, 0, 1) * math.pi) * 0,
                                                                         z0 + hh * np.where(v > 0.92, (1 - np.cos(np.clip((v - 0.92) / 0.08, 0, 1) * math.pi)) / 2, 0) + 0.002 * np.sin(u * 17 + k)], -1), 12, 14)
            # piega tonda sul lato lungo
            telo(f"panno_piega_{k}", img[:, :max(4, img.shape[1] // 10)], lambda u, v, z0=z0: np.stack([xc - Lp / 2 + u * Lp, yc + Wp / 2 + hh / 2 * np.sin(v * math.pi), z0 + hh / 2 - hh / 2 * np.cos(v * math.pi)], -1), 12, 8)
        # tavola sotto (non si posa il panno sulla terra)
        W("panno_tavola", trave(Lp + 0.1, Wp + 0.12, 0.012, centrata=True), 0, posa=posa_rt(0, (xc, yc, 0.005)), voxel=0.003)

    lato = 1 if rr.random() < 0.5 else -1                                  # da che parte del telaio stanno gli attrezzi
    xa = X_T + lato * (WF / 2 + 1.05); xb = X_T - lato * (WF / 2 + 1.0)
    y_mid = (Y_F + Y_B) / 2 if not A_PESI else -1.1
    if "filatoio_a_ruota_grande" in accanto:
        filatoio(xa, y_mid - 0.3, math.pi / 2 + lato * 0.25)
    if "arcolaio" in accanto:
        p = posto_libero(0.42, (xb - 0.4, xb + 0.4), (y_mid - 0.8, y_mid + 0.4));
        if p: arcolaio(*p)
    if "incannatoio" in accanto:
        p = posto_libero(0.45, (xb - 0.5, xb + 0.5), (Y_F - 1.6 if not A_PESI else -2.4, Y_F - 0.6 if not A_PESI else -1.2))
        if p: incannatoio(p[0], p[1], rr.uniform(-0.4, 0.4))
    if "conocchia_appoggiata" in accanto:
        xc = X_T - lato * (WF / 2 + 0.35)
        conocchia(xc, -0.2, appoggio_y=0.0)
    if "orditoio_a_muro" in accanto:
        orditoio(X_T + lato * (WF / 2 + 1.0) if "filatoio_a_ruota_grande" not in accanto else X_T - lato * (WF / 2 + 1.4))
    if "cesta_di_gomitoli_e_matasse" in accanto:
        p = posto_libero(0.3, (X_T - WF / 2 - 1.2, X_T + WF / 2 + 1.2), (-3.2, -0.6))
        if p: cesta(*p)
    if "panno_piegato_finito" in accanto:
        p = posto_libero(0.42, (X_T - WF / 2 - 1.5, X_T + WF / 2 + 1.5), (-3.2, -0.5))
        if p: panno_piegato(*p)

    # ------------------------------------------------------------------ pavimento (con peluria e fili sotto il telaio) e muro con finestra o porta
    FONDO = 4.2; X0 = X_T - STANZA / 2
    U, V, dep, col = MU.superficie("terra", STANZA, FONDO, SEME + 1, du=0.012)
    X = U + X0; Y = V - FONDO
    if "peluria_e_fili_a_terra" in segni:
        yc_ = (Y_F + Y_B) / 2 if not A_PESI else -0.5
        m = smooth(max(WF, 1.0) * 0.8, 0.0, np.hypot((X - X_T) * 0.8, Y - yc_)) * (vrum(X.shape, 2, SEME + 61) > 0.6)
        col = col * (1 - 0.5 * m[..., None]) + SC_(ORDITO) * 0.9 * (0.5 * m)[..., None]
        for k in range(int(rr.integers(5, 10))):
            p0 = np.array([X_T + rr.uniform(-0.6, 0.6) * WF, yc_ + rr.uniform(-0.6, 0.6), 0.002]); a = rr.uniform(0, 6.28)
            filo(f"filo_a_terra_{k}", [p0 + [0.08 * j * math.cos(a + 0.4 * math.sin(j)), 0.08 * j * math.sin(a + 0.4 * math.sin(j)), 0] for j in range(int(rr.integers(3, 8)))], 0.0012,
                 FILI[0] if k % 3 else SECONDO)
    lastra("pavimento", U, V, dep, col, piazza((X0, -FONDO, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, ruvido=0.92)
    ALTO = 3.2
    U, V, dep, col = MU.superficie("intonaco" if rr.random() < 0.65 else "pietra_locale", STANZA, ALTO, SEME + 2, du=0.01)
    X = U + X0; mk = None
    if FINESTRA:
        fx, fz, fw, fh = FINESTRA; mk = ~((np.abs(X - fx) < fw / 2) & (V > fz) & (V < fz + fh))
    if PORTA:
        px_, _, pw, ph = PORTA; mp = ~((np.abs(X - px_) < pw / 2) & (V < ph)); mk = mp if mk is None else (mk & mp)
    lastra("muro_di_fondo", U, V, dep, col, piazza((X0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=mk, ruvido=0.88)
    SP_M = 0.45
    def vano(nome, cx, z0, w, h, davanzale=True):
        """Spalle, cielo e davanzale del vano nel muro spesso; fuori un cielo chiaro che fa luce."""
        for s in (-1, 1):
            MU.faccia_piana(f"{nome}_spalla_{s}", "intonaco", (cx + s * w / 2, SP_M if s < 0 else 0.0, z0), (0, -1, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (-s, 0, 0), SP_M, h, SEME + 70 + s)
        MU.faccia_piana(f"{nome}_cielo", "intonaco", (cx - w / 2, SP_M, z0 + h), (1, 0, 0), (0, -1, 0), (0, 0, -1), w, SP_M, SEME + 72)
        if davanzale:
            W(f"{nome}_davanzale", trave(w + 0.12, SP_M + 0.06, 0.05, centrata=True), 0, posa=posa_rt(0, (cx, SP_M / 2 - 0.03, z0 - 0.025)), lucido=0.3)
        else:
            MU.faccia_piana(f"{nome}_soglia", "lastra_pietra", (cx - w / 2, 0.0, 0.005), (1, 0, 0), (0, 1, 0), (0, 0, 1), w, SP_M, SEME + 73)
        W(f"{nome}_architrave", trave(w + 0.3, SP_M, 0.14, centrata=True), 0, posa=posa_rt(0, (cx, SP_M / 2, z0 + h + 0.07)), spigoli=0.004)
        cielo = np.ones((8, 8, 3)) * SC_([0.85, 0.88, 0.92])
        o = telo(f"{nome}_luce", cielo, lambda u, v: np.stack([cx - w + u * 2 * w, np.full(u.shape, SP_M + 0.4), z0 - 0.3 + v * (h + 0.6)], -1), 2, 2)
        mt = o.data.materials[0]; p = mt.node_tree.nodes["Principled BSDF"]
        p.inputs["Emission Color"].default_value = (0.9, 0.93, 1.0, 1); p.inputs["Emission Strength"].default_value = 2.5
    if FINESTRA: vano("finestra", FINESTRA[0], FINESTRA[1], FINESTRA[2], FINESTRA[3])
    if PORTA: vano("porta", PORTA[0], 0.0, PORTA[2], PORTA[3], davanzale=False)

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "telaio.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "telaio.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "licci": licci, "sospensione": sospensione, "cassa": cassa, "arresto": arresto, "sedile": sedile, "tela": tela,
              "disegno": disegno, "sul_telaio": sul_telaio or ["niente"], "segni": segni or ["nessuno"], "accanto": accanto or ["niente"],
              "posto": posto, "essenza": legno_m, "filato": filato}
    def voce(nome, v):
        st = "costruito"
        if A_PESI and nome in ("sospensione", "cassa", "sedile"): st = "non si applica (telaio a pesi: licci sulle forcelle, si batte con la spada, si tesse in piedi)"
        if A_PESI and nome == "arresto": st = "non si applica (il subbio in alto si gira con la leva)"
        if A_PESI and nome == "sul_telaio" and any(x in (v or []) for x in ("tempiale", "forbici_appese", "lucerna_appesa")): st = "costruito in parte (sul telaio a pesi solo le spole)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · tela larga {WT_:.2f} m · {NL} licci" + ("" if A_PESI else f" · petto a {HP:.2f} m"),
             f"{t_(disegno)} · {t_(filato)} · {t_(tela)}" + ("" if A_PESI else f" · {t_(sospensione)} · {t_(cassa)}"),
             "accanto: " + (", ".join(t_(x) for x in accanto) or "niente"),
             ", ".join(t_(x) for x in (sul_telaio + segni)[:4])]
    AG = aggancio([STANZA, FONDO, ALTO_T], "pavimento" if not A_PESI else "muro", lavoro=1.0, telaio=AG_T,
                  luce={"finestra": FINESTRA, "porta": PORTA, "nota": "il telaio vuole la luce del giorno davanti o di lato (finestra nel muro di fondo dell'edificio)"},
                  vista_azimut=35.0 if lato > 0 else -35.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [STANZA, FONDO, ALTO], "aggancio": AG},
              open(os.path.join(OUT, "telaio.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TELAIO OK", tipo, licci, sospensione, cassa, arresto, sedile, tela, disegno, filato, accanto, sul_telaio, segni)
