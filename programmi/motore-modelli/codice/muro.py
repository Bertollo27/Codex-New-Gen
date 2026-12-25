# Muro in pietra «non a corsi» (E2231) come pezzo della libreria di regole (24/12).
# Libreria: faccia(L, H, seme, P) -> U, V, profondità, colore (griglie numpy) per una faccia del muro.
#   La usano stanza.py (muri dell'angolo) e questo script (tratto di muro a sé, per la prova da 10).
# Uso a sé:  python3 muro.py SEME CARTELLA      (CURSORI='{"usura":1,"eta":1,"asimmetria":1}')
#   -> CARTELLA/muro.blend + muro.json (registro: seme, misure, segni con motivo)
# Regole: regole/muro.json (misure del tratto a sé) e le stesse E2231-R02/R03 della stanza.
#
# Correzione 24/12 (bordi «a cucitura» lungo i giunti nei 6 angoli): il bordo del concio si calcolava solo
# contro il SECONDO centro più vicino, quindi dove cambiava il vicino il bordo saltava a zig-zag; in più la malta
# aveva un rumore fine (cella 13 mm) che faceva perline lungo il giunto. Ora la distanza dal bordo è la minima
# fra i bordi con i 4 vicini, misurata in metri (non nello spazio stirato), e la malta ha solo rumore largo.
import math, os, sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import zoom, gaussian_filter

def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vrum(shape, cella, seme):
    """Rumore a valori (griglia casuale interpolata): niente trama regolare, a differenza delle onde."""
    r = np.random.default_rng(seme); g = r.normal(size=(shape[0] // cella + 3, shape[1] // cella + 3))
    z = zoom(g, cella, order=3)[:shape[0], :shape[1]]; return z / (z.std() + 1e-9)

def bordo(U, V, pts, S):
    """Distanza in metri dal bordo del concio più vicino (>0 dentro), nella metrica stirata di S in orizzontale.
    Minimo sui bordi con i 4 vicini: niente salti dove cambia il secondo vicino."""
    tree = cKDTree(np.c_[pts[:, 0] / S, pts[:, 1]])
    Q = np.c_[U.ravel() / S, V.ravel()]
    _, k = tree.query(Q, k=5)
    c1 = tree.data[k[:, 0]]; b = np.full(len(Q), np.inf)
    for j in range(1, 5):
        cj = tree.data[k[:, j]]; d = cj - c1; nd = np.linalg.norm(d, axis=1)[:, None] + 1e-12; n = d / nd
        bs = (((c1 + cj) / 2 - Q) * n).sum(1)                       # distanza dal bordo nello spazio stirato
        g = np.sqrt((n[:, 0] / S) ** 2 + n[:, 1] ** 2)               # quanto cresce per metro vero
        b = np.minimum(b, bs / g)
    return b.reshape(U.shape), k[:, 0].reshape(U.shape)

def faccia(L, H, seme, P, du=0.0045, umido=0.0, corsi="irregolari", info=None):
    """Una faccia del muro, L x H metri. P: concio_h, concio_w_su_h, giunto_su_h, rilievo_su_h, pietra (materiale/1).
    corsi: «irregolari» (non a corsi), «filari» (corsi orizzontali), «filari_alterni» (alti e bassi). info: dict che
    riceve indice del concio, distanza dal bordo e giunto (per muschio, rappezzi, segni)."""
    U, V = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij")
    r = np.random.default_rng(seme)
    CH, CWH = P["concio_h"], P["concio_w_su_h"]
    pts = []; zc = -0.05
    k = 0
    while zc < H + 0.2:                                              # corsi irregolari (regolarità ~0,1 per «non a corsi»)
        h = CH * (r.uniform(0.75, 1.3) if corsi == "irregolari" else (r.uniform(0.9, 1.1) * (1.0 if corsi == "filari" or k % 2 == 0 else 0.6)))
        xc = -r.uniform(0, 0.2); dz = 0.035 if corsi == "irregolari" else 0.006
        while xc < L + 0.3:
            w = h * CWH * r.uniform(0.7, 1.35); pts.append((xc + w / 2, zc + h / 2 + r.normal(0, dz), w, h)); xc += w
        zc += h * (r.uniform(0.75, 1.0) if corsi == "irregolari" else 1.0); k += 1
    pts = np.array(pts)
    b, i1 = bordo(U, V, pts, 1.8)
    hc = pts[i1, 3]; giunto = P["giunto_su_h"] * hc; rilievo = P["rilievo_su_h"] * hc   # E2231-R02/R03 (dubbio)
    jw = 0.007 + 0.0025 * vrum(U.shape, 40, seme + 1)                # mezza larghezza del giunto, varia piano (18 cm)
    dentro = smooth(jw, jw + 0.03, b)
    morb = r.uniform(0.013, 0.045, len(pts))[i1]                     # orlo vivo o smussato, concio per concio
    cupola = rilievo * smooth(0.0, 1.0, np.maximum(b - jw, 0) / morb) ** 0.8
    ang = r.uniform(0, math.pi, len(pts))[i1]; cresta = r.uniform(0.0, 0.08, len(pts))[i1]
    cupola = cupola - cresta * np.abs((U - pts[i1, 0]) * np.cos(ang) + (V - pts[i1, 1]) * np.sin(ang)) * smooth(jw, jw + 0.02, b)
    tu = r.normal(0, 0.03, len(pts))[i1]; tv = r.normal(0, 0.03, len(pts))[i1]
    piano = tu * (U - pts[i1, 0]) + tv * (V - pts[i1, 1])
    scaglie = 0.0014 * vrum(U.shape, 14, seme + 2) + 0.0005 * vrum(U.shape, 4, seme + 3)
    malta = -giunto + 0.0012 * vrum(U.shape, 12, seme + 4)          # malta: solo ondulazione larga, niente perline
    dep = dentro * (cupola + piano + scaglie * (1 + 1.5 * smooth(0.05, 0.0, b - jw))) + (1 - dentro) * malta
    pi = P["pietra"]                                                 # tipo di pietra: regole/materiali/pietra-*.json
    tinte = lin(np.array(pi["tinte"]))
    t = 0.82 * tinte[r.integers(0, len(tinte), len(pts))][i1] * (0.9 + 0.2 * r.random(len(pts)))[i1][..., None]
    grana = 1 + pi["grana"] * vrum(U.shape, 10, seme + 5) + 0.04 * vrum(U.shape, 2, seme + 6)
    col = t * grana[..., None]
    col = col * dentro[..., None] + lin(pi["malta"])[None, None, :] * (1 - dentro)[..., None] * (0.92 + 0.08 * grana[..., None])
    cav = smooth(jw + 0.012, jw - 0.004, b)                          # parete del giunto: scura
    col = col * (1 - 0.55 * (cav * dentro)[..., None])
    if info is not None: info.update(pid=i1, bd=b - jw, giunto=1 - dentro)
    if umido > 0:                                                    # umido che risale al piede
        pie = smooth(umido + 0.06 * vrum(U.shape, 60, seme + 7), 0.0, V)
        col = col * (1 - 0.35 * pie[..., None])
    return U, V, dep, col

# ---- in Blender: una faccia come griglia, colore in un'immagine (UV piana) + mappa delle normali del dettaglio fine,
#      poi la maglia si sfoltisce tenendo i bordi. La usano muro.py e pavimento.py.
from scipy.ndimage import gaussian_filter
def immagine(nome, arr, colore):
    import bpy
    nu, nv = arr.shape[:2]; img = bpy.data.images.new(nome, nu, nv, float_buffer=False)
    if not colore: img.colorspace_settings.name = "Non-Color"
    px = np.concatenate([np.clip(arr, 0, 1), np.ones((nu, nv, 1))], -1).transpose(1, 0, 2)   # righe = V
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG" if colore else "PNG"; img.pack(); return img
def lastra_blender(nome, U, V, dep, col, posa, ridotto, ruvido=0.92):
    """Faccia come griglia; colore in un'immagine (UV piana), poi la maglia si sfoltisce tenendo i bordi."""
    import bpy
    nu, nv = U.shape; me = bpy.data.meshes.new(nome)
    dep = gaussian_filter(dep, 0.8)                                  # orli senza scalini della griglia
    Pp = posa(U, V, dep).reshape(-1, 3); idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(Pp)); me.vertices.foreach_set("co", Pp.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4))
    me.update()
    uv = me.uv_layers.new(name="UV"); uu = (U / U.max()).ravel(); vv = (V / V.max()).ravel()
    uv.data.foreach_set("uv", np.stack([uu[q.ravel()], vv[q.ravel()]], -1).ravel())
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
    img = immagine(nome, srgb, True)
    # mappa delle normali dal dettaglio fine (sopra ~2 cm): la maglia sfoltita tiene le forme, la mappa scaglie e giunti
    du_ = U[1, 0] - U[0, 0]; fine = dep - gaussian_filter(dep, 0.02 / du_)
    gu, gv = np.gradient(gaussian_filter(fine, 1.2), du_)   # 1,2 px: niente scalini della griglia sugli orli
    nn = np.stack([-gu, -gv, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    nimg = immagine(nome + "_normali", nn * 0.5 + 0.5, False)
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nimg; nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 0.7
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = ridotto
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=d.name)
    o.data.shade_smooth(); return o


# ======================================================================= tratto di muro a sé
def _variabile(sv, sezione, vid):
    for v in sv["sezioni"][sezione]:
        if v["id"] == vid: return {x["id"]: x.get("frequenza", 0.0) for x in v["valori"]}
    return {}

def _estrai(r, freq, ammessi=None):
    ids = [k for k in freq if ammessi is None or k in ammessi] or list(ammessi or freq)
    p = np.array([max(freq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(r.choice(len(ids), p=p / p.sum()))]

if __name__ == "__main__":
    import bpy, glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from schede import RegoleSchede
    from regole import RICERCA, CARTELLA_REGOLE
    import muro_facce as MF
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = RegoleSchede("muro", SEME)        # pietra e stato dalle schede; tipo, finitura, parti… dalla scheda delle variabili
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))
    F = REG["facce"]; CO = REG["coerenza_tipi"]; NC = REG["variabili"]["non_costruibili"]; avvisi = []
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "muro.json"), encoding="utf-8"))
    fq = lambda sez, vid: _variabile(sv, sez, vid)
    lista = lambda v: v if isinstance(v, list) else [x for x in str(v).split(",") if x]
    tipo = SC.get("tipo") or _estrai(R.caso("tipo"), fq("forma_base", "tipo"))
    app_ok = CO["apparecchio"][tipo]
    apparecchio = (SC.get("apparecchio") or (_estrai(R.caso("apparecchio"), fq("struttura", "apparecchio"), app_ok) if app_ok else None))
    if apparecchio and app_ok and apparecchio not in app_ok: avvisi.append(f"apparecchio «{apparecchio}» contro la coerenza con «{tipo}»")
    fin_ok = CO["finitura"].get(tipo)
    finitura = SC.get("finitura") or _estrai(R.caso("finitura"), fq("forma_base", "finitura"), fin_ok)
    if fin_ok and finitura not in fin_ok: avvisi.append(f"finitura «{finitura}» non si applica a «{tipo}»"); finitura = "a_vista"
    profilo = SC.get("profilo") or _estrai(R.caso("profilo"), fq("forma_base", "profilo"))
    mat_ok = CO["materiale"][tipo]
    materiale = SC.get("materiale_muro") or _estrai(R.caso("materiale"), fq("materiali_finitura_decoro", "materiale"), mat_ok)
    rp = R.caso("parti"); fp = fq("struttura", "parti")
    parti = lista(SC["parti"]) if "parti" in SC else [p for p, f in fp.items() if p not in NC["parti"] and rp.random() < f]
    if tipo == "graticcio" and "zoccolo" not in parti: parti.append("zoccolo")        # il graticcio sta sempre su uno zoccolo
    rs = R.caso("superficie"); fs = fq("sopra_addosso", "superficie")
    superficie = lista(SC["superficie"]) if "superficie" in SC else ([_estrai(rs, fs)] + ([_estrai(rs, fs)] if rs.random() < 0.35 else []))
    superficie = list(dict.fromkeys(x for x in superficie if not (x == "pulito" and len(superficie) > 1)))
    decoro = SC.get("decoro") or _estrai(R.caso("decoro"), fq("materiali_finitura_decoro", "decoro"))
    al_piede = SC.get("al_piede") or _estrai(R.caso("al_piede"), fq("attorno", "al_piede"), ["niente", "erba_alta"])
    # materiali dai file delle schede
    def carica(nome):
        f = CO["file_materiale"][nome]
        if f.endswith("*"):
            cand = [json.load(open(x, encoding="utf-8")) for x in sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", f[:-1] + "*.json")))]
            return cand[int(R.caso("mat_" + nome).integers(len(cand)))]
        return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f + ".json"), encoding="utf-8"))
    pietra = R.materiale                                  # pietra della zona (zoccolo, cantonali, pietrame)
    mat = pietra if materiale == "pietra_locale" else carica(materiale)
    ferro = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "metallo-ferro_battuto.json"), encoding="utf-8"))
    L = R.misura("lungo"); H = R.misura("alto")
    SP = float(R.caso("spessore").uniform(*REG["misure"]["spessore_per_tipo"][tipo]))
    P = {k: R.misura(k) for k in ("concio_h", "concio_w_su_h", "giunto_su_h", "rilievo_su_h")}; P["pietra"] = pietra
    UM = R.segno("umido_piede") or 0.0
    if "umido_al_piede" in superficie and not UM: UM = 0.25
    if "umido_al_piede" not in superficie: UM = 0.0
    R.registro["scelte"].update({"tipo": tipo, "apparecchio": apparecchio, "finitura": finitura, "profilo": profilo, "materiale_muro": materiale,
                                 "parti": parti, "superficie": superficie, "decoro": decoro, "al_piede": al_piede})
    DU = 0.0045; MF.DU = DU

    def faccia_tipo(Lx, Hx, seme, du, principale=True):
        """Faccia del tipo scelto (davanti/dietro); le teste e la sommità usano la stessa struttura, senza strati."""
        U, V = np.meshgrid(np.arange(0, Lx + du / 2, du), np.arange(0, Hx + du / 2, du), indexing="ij")
        r = np.random.default_rng(seme); info = {}
        if tipo in ("pietra_non_a_corsi", "pietra_a_corsi") and apparecchio == "a_spina_di_pesce":
            dep, col, info = MF.pezzi(U, V, seme, pietra, MF.righe_spina(r, Lx, Hx, F), 0.007, 0.004, 0.012, ruvido=0.003)
        elif tipo in ("pietra_non_a_corsi", "pietra_a_corsi"):
            corsi = "irregolari" if tipo == "pietra_non_a_corsi" else ("filari_alterni" if apparecchio == "a_filari_alterni" else "filari")
            dep, col = faccia(Lx, Hx, seme, P, du=du, umido=0.0, corsi=corsi, info=info)[2:]
        elif tipo == "conci_squadrati":
            dep, col, info = MF.pezzi(U, V, seme, pietra, MF.righe_conci(r, Lx, Hx, apparecchio == "a_filari_alterni", F), 0.004, 0.003, 0.01, ruvido=0.0015)
        elif tipo == "mattoni":
            righe, mis = MF.righe_mattoni(r, Lx, Hx, apparecchio, F); R.registro["misure"].update(mis)
            dep, col, info = MF.pezzi(U, V, seme, dict(mat, tinte_b=[[c * 0.8 for c in t] for t in mat["tinte"]]), righe, 0.005, 0.0012, 0.004)
        elif tipo == "graticcio":
            if finitura == "a_vista": riemp = F["riempimento_a_vista"]
            else: riemp = F["intonaci"][finitura]
            dep, col, info = MF.graticcio(U, V, Lx, Hx, seme, apparecchio, mat, riemp, P, F)
        elif tipo == "terra_cruda":
            dep, col, info = MF.terra_cruda(U, V, seme, mat, F)
        else:
            dep, col, info = MF.tronchi(U, V, seme, mat, F, sfasa=0.0 if principale else 0.12)
        return U, V, dep, col, info

    def strati(U, V, dep, col, info, seme):
        """Finitura, parti, superficie, decoro, piede: sopra la faccia, nell'ordine in cui il muro li riceve."""
        r = np.random.default_rng(seme); Lx, Hx = U.max(), V.max(); stato = {}
        if "rappezzi_e_pietre_di_spoglio" in superficie: col = MF.rappezzi(U, V, Lx, Hx, col, seme + 8, info, pietra, tipo)   # sulle pietre del muro, prima delle parti
        dep, col, pinfo = MF.parti_muro(U, V, Lx, Hx, dep, col, seme + 1, [p for p in parti if p != "cantonali"], tipo, P, F, ferro)
        salva = (V < pinfo["zoccolo"]) if "zoccolo" in pinfo else None
        if finitura in ("cantonali_squadrati",) or "cantonali" in parti:
            if tipo in ("graticcio", "tronchi"): stato["cantonali"] = "non si applica"
            else:
                reg, cd, cc = MF.cantonali(U, V, Lx, Hx, seme + 2, pietra, F)
                dep = np.where(reg, cd, dep); col = np.where(reg[..., None], cc, col); salva = reg if salva is None else (salva | reg)
        if finitura in ("intonaco_di_terra", "intonaco_dipinto", "scialbo_di_calce") and tipo == "graticcio":
            pass                                                      # nel graticcio la finitura è il riempimento
        elif finitura in ("intonaco_di_terra", "intonaco_dipinto"):
            buchi = 0.55 if "intonaco_caduto" in superficie else 0.08 * R.cursori["eta"]
            dep, col = MF.intonaca(U, V, dep, col, seme + 3, F["intonaci"][finitura], r.uniform(*F["intonaco_spesso"]), buchi, salva)
        elif finitura == "scialbo_di_calce":
            d2, c2 = MF.scialbo(U, V, dep, col, seme + 3, F["intonaci"]["scialbo_di_calce"], 0.6 if "intonaco_caduto" in superficie else 0.25)
            dep = np.where(salva, dep, d2) if salva is not None else d2; col = np.where(salva[..., None], col, c2) if salva is not None else c2
        elif "intonaco_caduto" in superficie:                         # muro a vista con resti di un vecchio intonaco
            d2, c2 = MF.intonaca(U, V, dep, col, seme + 3, F["intonaci"]["scialbo_di_calce"], 0.008, 0.85, salva)
            dep, col = d2, c2
        if finitura == "intonaco_dipinto": col = MF.dipinto(U, V, col, seme + 4, F, r, info.get("riempimento") if tipo == "graticcio" else (None if salva is None else ~salva))
        if "muschio_e_licheni" in superficie: dep, col = MF.muschio(U, V, dep, col, seme + 5, np.asarray(info.get("giunto", 0.3)) * np.ones(U.shape), Hx)
        if "crepe" in superficie: dep, col = MF.crepa(U, V, Lx, Hx, dep, col, seme + 6)
        if "fuliggine" in superficie: col = MF.fuliggine(U, V, Lx, Hx, col, seme + 7)
        if "graffiti_e_segni" in superficie: dep, col = MF.graffiti(U, V, Lx, dep, col, seme + 9)
        if UM > 0:
            pie = smooth(UM + 0.06 * vrum(U.shape, 60, seme + 10), 0.0, V); col = col * (1 - 0.35 * pie[..., None])
        if decoro == "segno": dep, col = MF.segni_di_cava(U, V, Lx, Hx, dep, col, seme + 11, info)
        elif decoro == "stemma_o_iscrizione": dep, col = MF.stemma(U, V, Lx, Hx, dep, col, seme + 12)
        elif decoro == "intaglio":
            if tipo == "graticcio": dep, col = MF.intagli(U, V, dep, col, info, seme + 13)
            else: stato["decoro"] = "non si applica"
        if "edera" in superficie: dep, col = MF.edera(U, V, Lx, Hx, dep, col, seme + 14, F)
        if al_piede == "erba_alta": dep, col = MF.erba(U, V, Lx, dep, col, seme + 15, F)
        return dep, col, stato, pinfo

    # profilo: scarpa (piede più avanti) o fuori piombo (pancia), sulla faccia davanti; le teste lo seguono
    rprof = R.caso("profilo_misura")
    if profilo == "con_scarpa":
        ang = math.radians(rprof.uniform(*REG["misure"]["scarpa_gradi"]["campo"])); fuori = lambda V: (H - V) * math.tan(ang)
        R.registro["misure"]["scarpa_gradi"] = round(math.degrees(ang), 1)
    elif profilo == "fuori_piombo":
        a = rprof.uniform(0.03, 0.07); fuori = lambda V: a * np.sin(math.pi * np.clip(V / H, 0, 1)) + 0.4 * a * V / H
        R.registro["misure"]["pancia_m"] = round(a, 3)
    else: fuori = lambda V: 0.0 * V
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    U, V, dep, col, info = faccia_tipo(L, H, SEME * 100 + 3, DU)
    dep, col, stato, pinfo = strati(U, V, dep, col, info, SEME * 100 + 50)
    lastra_blender("davanti", U, V, dep + fuori(V), col, lambda U, V, d: np.stack([U - L / 2, -SP / 2 - d, V], -1), 0.05)
    U, V, dep, col, info = faccia_tipo(L, H, SEME * 100 + 9, 0.009, principale=False)
    lastra_blender("dietro", U, V, dep, col, lambda U, V, d: np.stack([L / 2 - U, SP / 2 + d, V], -1), 0.1)
    # testa e sommità: la stessa struttura in sezione; le teste si allargano col profilo della faccia davanti
    for nome, (Lx, Hx, posa) in {
        "sopra": (L, SP, lambda U, V, d: np.stack([U - L / 2, V - SP / 2, H + d * 0.5], -1)),
        "fianco_sx": (SP, H, lambda U, V, d: np.stack([-L / 2 - d * 0.5 + 0 * U, U * (SP + fuori(V)) / SP - SP / 2 - fuori(V), V], -1)),
        "fianco_dx": (SP, H, lambda U, V, d: np.stack([L / 2 + d * 0.5 + 0 * U, SP / 2 - U * (SP + fuori(V)) / SP, V], -1))}.items():
        U, V, dep, col, _ = faccia_tipo(Lx, Hx, SEME * 100 + 20 + len(nome), 0.009, principale=False)
        if nome == "sopra" and "coronamento_di_pietre_a_coltello" in parti:
            sp_ = (np.sin(2 * math.pi * U / 0.07) * 0.5 + 0.5) ** 0.5; dep = 0.04 + 0.03 * sp_ * smooth(0.0, 0.05, np.minimum(V, SP - V))
            col = lin(np.array(pietra["tinte"][0])) * (0.75 + 0.35 * sp_)[..., None] * (0.9 + 0.15 * vrum(U.shape, 3, SEME))[..., None]
        lastra_blender(nome, U, V, dep, col, posa, 0.1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "muro.blend"))
    # registro delle variabili: valore e stato per la prova di copertura
    def voce(nome, chiave, valore, st=None):
        nc = NC.get(nome, [])
        if st is None: st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": chiave, "valore": valore, "stato": st, "valori_non_costruibili": nc}
    G = REG["variabili"]["gruppi"]
    R.registro["variabili"] = {
        "tipo": voce("tipo", G["tipo"], tipo), "finitura": voce("finitura", G["finitura"], finitura), "profilo": voce("profilo", G["profilo"], profilo),
        "apparecchio": voce("apparecchio", G["apparecchio"], apparecchio), "parti": voce("parti", G["parti"], parti),
        "superficie": voce("superficie", G["superficie"], superficie), "al_piede": voce("al_piede", G["al_piede"], al_piede),
        "materiale": voce("materiale", G["materiale"], materiale), "decoro": voce("decoro", G["decoro"], decoro, stato.get("decoro"))}
    tit = {"pietra_locale": pietra["titolo"]}.get(materiale, mat.get("titolo", materiale))
    righe = [f"{L:.2f} × {H:.2f} m, spessore {SP:.2f}",
             " · ".join(x for x in (tipo.replace("_", " "), (apparecchio or "").replace("graticcio_", "").replace("mattoni_", "").replace("_", " "), tit) if x),
             " · ".join(x for x in (finitura.replace("_", " "), profilo.replace("_", " ") if profilo != "a_piombo" else None) if x),
             ", ".join(x.replace("_", " ") for x in parti + [s for s in superficie if s != "pulito"] + ([decoro.replace("_", " ")] if decoro != "nessuno" else []) + (["erba al piede"] if al_piede == "erba_alta" else []))]
    json.dump({"seme": SEME, "pietra": pietra["titolo"], "tipo": tipo, "regole": R.registro, "avvisi": avvisi, "righe_pezzo": [x for x in righe if x],
               "ingombro_m": [round(L, 3), round(SP, 3), round(H, 3)]},
              open(os.path.join(OUT, "muro.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("MURO OK", round(L, 2), round(H, 2), round(SP, 2), tipo, apparecchio, finitura, profilo, parti, superficie, decoro, *avvisi)
