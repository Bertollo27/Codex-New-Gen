# Parti comuni degli IMPIANTI DEI MESTIERI (forgia, forno del fornaio, bancone, macina, telaio, tornio e fornace,
# vasche, carbonaia, torchio) · thread «Creare gli impianti dei mestieri» (25/12). File di questo thread: gli altri
# pezzi non lo usano. Riusa le librerie comuni del guscio (muro, muro_facce, porta, finestra) e del legno (legno.py).
#
#   Scelte    estrazione dalla scheda delle variabili (frequenze × «sposta» del contesto, insiemi, scelte fissate)
#   Murature  facce a griglia in muratura (pietra, mattoni, argilla, intonaco, pietra squadrata) con fuliggine,
#             scatole, trapezi e anelli (le stesse superfici del camino, approvato col guscio della casa)
#   Pezzi     parti a solido con rifusione (legno.pezzo): legno venato, cuoio, ferro, pietra, con spigoli a tratti
#   aggancio  voce comune che gli edifici speciali leggono per ospitare il pezzo (accordo del 25/12)
# Coordinate di tutti gli impianti: origine al centro della faccia posteriore a terra, z=0 pavimento, chi guarda sta
# a y negativo; «sinistra/destra» sono quelle del pezzo (di chi ci lavora davanti, guardando verso +y).
import math, os, sys, json, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import legno as legno_tex, lastra, griglia, _variabile
from finestra import piazza

QUI = os.path.dirname(os.path.abspath(__file__))


def colori_studio(sezione, ident):
    """Colore sRGB misurato o canonico dallo studio delle usure (usura/colori/colori-materiali.json)."""
    from regole import RICERCA
    d = json.load(open(os.path.join(RICERCA, "usura", "colori", "colori-materiali.json"), encoding="utf-8"))
    for x in d.get(sezione, []):
        if x.get("id") == ident: return x["srgb"]
    raise KeyError(ident)


class Scelte:
    """Scelte dalla scheda delle variabili: frequenze spostate dal contesto (lusso, epoca, regione…), scelte fissate dal
    master (SCHEDE / STRATI) che vincono sempre, insiemi (parti, addosso) estratti valore per valore."""
    def __init__(self, R, scheda, contesto):
        from schede import fattore_sposta
        from regole import RICERCA
        self.R, self.SC = R, R._scelte
        self.sv = json.load(open(os.path.join(RICERCA, "schede-variabili", scheda + ".json"), encoding="utf-8"))
        self.CM = self.sv.get("caso_medio", ""); self.ctx = contesto; self._fs = fattore_sposta
        self.prese = {}

    def var(self, sez, vid): return _variabile(self.sv, sez, vid)

    def freq(self, sez, vid):
        out = {}
        for x in self.var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                c = self.ctx.get(cod)
                if cod == "V-DIS" and c:            # per famiglia: «acqua:abbondante»
                    fam = next((k.split(":")[0] for k in fatt), None); c = f"{fam}:{self.ctx.get('V-DIS:' + fam, 'normale')}" if fam else c
                if c: f *= self._fs(cod, fatt, c, self.CM)
            out[x["id"]] = f
        return out

    def una(self, nome, sez, vid, ammessi=None, escludi=()):
        if nome in self.SC: v = self.SC[nome]; self.prese[nome] = v; return v
        fq = self.freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); v = ids[int(self.R.caso(nome).choice(len(ids), p=p / p.sum()))]
        self.prese[nome] = v; return v

    def insieme(self, nome, sez, vid, ammessi=None):
        if nome in self.SC:
            v = self.SC[nome]; v = v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        else:
            v = [k for k, f in self.freq(sez, vid).items() if (ammessi is None or k in ammessi) and self.R.caso(nome + ":" + k).random() < min(f, 0.97)]   # un dado per valore: semi vicini non si somigliano
        v = [x for x in v if x not in ("nessuno", "nessuna", "niente")]; self.prese[nome] = v; return v

    def misura(self, nome, chiave=None, rng=None):
        v = self.var("misure", nome); c = v.get("per_forma", {}).get(chiave) or v["campo"]; m = v.get("moda", (c[0] + c[1]) / 2)
        m = min(max(m, c[0]), c[1]); r = rng or self.R.caso("misura:" + nome)
        return float(r.triangular(c[0], m, c[1])) if c[1] > c[0] else float(c[0])


def annerisci(col, s):
    """Fuliggine: scurisce moltiplicando (la trama del muro resta) e stende un velo uniforme che smorza le macchie larghe
    dell'intonaco e delle pietre sotto; senza il velo, sotto la fuliggine le chiazze dell'argilla risaltano come vernice."""
    s = np.clip(s, 0, 0.92)[..., None]
    return col * (1 - 0.6 * s) * (1 - 0.45 * s) + lin([0.035, 0.03, 0.028]) * 0.45 * s


class Murature:
    """Facce in muratura a griglia (rilievo + colore in immagine + normali fini), come nel camino del guscio."""
    def __init__(self, R, seme, eta=1.0):
        from regole import CARTELLA_REGOLE
        mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
        self.FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
        cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json")))
        self.PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
        self.MAT, self.TB, self.FE = mat_("terracotta-mattone"), mat_("terra-battuta-bruna"), mat_("metallo-ferro_battuto")
        self.LG = mat_("legno-quercia"); self.seme = seme; self.ETA = eta

    def superficie(self, tipo_s, L, H, seme, du=0.008):
        U, V = griglia(L, H, du); r = np.random.default_rng(seme); PI, FM = self.PI, self.FM
        if tipo_s in ("pietra_locale", "intonaco", "argilla", "argilla_e_pietre"):
            dep, col = faccia(L, H, seme, {"concio_h": 0.16 if tipo_s != "argilla_e_pietre" else 0.12, "concio_w_su_h": 1.6, "giunto_su_h": 0.08,
                                         "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            if tipo_s in ("intonaco", "argilla", "argilla_e_pietre"):
                tinta = FM["intonaci"]["intonaco_di_terra" if tipo_s != "intonaco" else ("scialbo_di_calce" if r.random() < 0.5 else "intonaco_di_terra")]
                # dove l'intonaco è caduto la pietra non torna pulita: nelle foto di muri scrostati giunti e pietre tengono
                # un velo di malta e di calce dell'intonaco, quindi la lacuna resta vicina al tono dell'intonaco e non fa
                # una macchia scura (le chiazze scure sembravano vernice nera, Nico 25/12)
                tl = lin(np.array(tinta)); vel = 0.38 + 0.12 * vrum(U.shape, 9, seme + 7)
                col = col * (1 - vel[..., None]) + tl * vel[..., None] * 0.92
                dep, col = MF.intonaca(U, V, dep, col, seme + 3, tinta, 0.012, {"argilla": 0.18, "argilla_e_pietre": 0.45}.get(tipo_s, 0.1) * self.ETA, None)
        elif tipo_s == "pietra_squadrata":
            dep, col, _ = MF.pezzi(U, V, seme, PI, MF.righe_conci(r, L, H, False, FM), 0.004, 0.003, 0.01, ruvido=0.0015)
        elif tipo_s == "mattoni":
            righe, _ = MF.righe_mattoni(r, L, H, "mattoni_a_fascia", FM)
            dep, col, _ = MF.pezzi(U, V, seme, dict(self.MAT, tinte_b=[[k * 0.8 for k in t] for t in self.MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
        elif tipo_s == "terra":
            TB = self.TB; t = lin(np.array(TB["tinte"][int(r.integers(len(TB["tinte"])))]))
            n = vrum(U.shape, 12, seme) * TB["grana"] + 0.1 * vrum(U.shape, 50, seme + 1)
            col = t * (1 + n)[..., None]; dep = 0.003 * vrum(U.shape, 6, seme + 2)
        elif tipo_s == "lastra_pietra":          # piano di lastre (bordo, soglia): pochi pezzi grandi
            righe = []; z = 0
            while z < H: h = r.uniform(0.25, 0.45); righe.append((z, h)); z += h
            dep, col, _ = MF.pezzi(U, V, seme, PI, MF.righe_conci(r, L, H, False, FM), 0.003, 0.002, 0.012, ruvido=0.002)
        else:                                    # legno (tavole)
            col, dep = legno_tex(U, V, self.LG, seme, verticale=False, eta=self.ETA)
        return U, V, dep, col

    @staticmethod
    def fuliggine(U, V, col, forza, seme, dall_alto=False):
        if forza <= 0: return col
        g = smooth(0, V.max() + 1e-6, V) if not dall_alto else smooth(V.max() + 1e-6, 0, V)
        # sfumatura continua che scurisce moltiplicando (resta la trama della pietra); niente nuvole di rumore largo,
        # che sul muro sembravano chiazze di vernice nera (Nico, 25/12): solo una grana fine e più nero nei giunti
        s = np.clip(forza * (0.55 + 0.45 * g) * (0.92 + 0.08 * vrum(U.shape, 3, seme)), 0, 0.9)
        return annerisci(col, s)

    def faccia_piana(self, nome, tipo_s, O, ax, ay, an, L, H, seme, du=0.008, ful=0.0, maschera=None, rid=0.15, extra=None, ful_alto=False):
        U, V, dep, col = self.superficie(tipo_s, L, H, seme, du)
        col = self.fuliggine(U, V, col, ful, seme + 9, ful_alto)
        if extra: dep, col = extra(U, V, dep, col)
        return lastra(nome, U, V, dep, col, piazza(O, ax, ay, an), rid, maschera=maschera, ruvido=0.85)

    def scatola(self, nome, tipo_s, dx, dy, dz, centro, seme, du=0.008, ful=0.0, senza=("sotto",), extra=None, ful_alto=False):
        """Sei facce (meno quelle «senza»); extra(faccia, U, V, dep, col) ritocca ogni faccia (sbrecciature, vetrificato)."""
        cx, cy, cz = centro; hx, hy, hz = dx / 2, dy / 2, dz / 2; out = {}
        facce = {"davanti": ((dx, dz), (cx - hx, cy - hy, cz - hz), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
                 "dietro": ((dx, dz), (cx + hx, cy + hy, cz - hz), (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
                 "sopra": ((dx, dy), (cx - hx, cy - hy, cz + hz), (1, 0, 0), (0, 1, 0), (0, 0, 1)),
                 "sotto": ((dx, dy), (cx - hx, cy + hy, cz - hz), (1, 0, 0), (0, -1, 0), (0, 0, -1)),
                 "sx": ((dy, dz), (cx - hx, cy + hy, cz - hz), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
                 "dx": ((dy, dz), (cx + hx, cy - hy, cz - hz), (0, 1, 0), (0, 0, 1), (1, 0, 0))}
        for k, ((a, b), O, ax, ay, an) in facce.items():
            if k in senza: continue
            ex = (lambda U, V, d, c, k=k: extra(k, U, V, d, c)) if extra else None
            out[k] = self.faccia_piana(f"{nome}_{k}", tipo_s, O, ax, ay, an, a, b, seme + sum(map(ord, k)) % 97, du, ful, extra=ex, ful_alto=ful_alto)
        return out

    def trapezio(self, nome, tipo_s, p0, p1, p2, p3, seme, du=0.008, ful=0.0, extra=None):
        """Faccia a quattro vertici (basso sx, basso dx, alto dx, alto sx), griglia stesa per interpolazione."""
        p0, p1, p2, p3 = (np.array(p, float) for p in (p0, p1, p2, p3))
        L = max(np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p3)); H = max(np.linalg.norm(p3 - p0), np.linalg.norm(p2 - p1))
        n = np.cross(p1 - p0, p3 - p0); n /= np.linalg.norm(n) + 1e-9
        U, V, dep, col = self.superficie(tipo_s, L, H, seme, du); col = self.fuliggine(U, V, col, ful, seme + 9, dall_alto=True)
        if extra: dep, col = extra(U, V, dep, col)
        def posa(U_, V_, d):
            u = (U_ / L)[..., None]; v = (V_ / H)[..., None]
            return (1 - v) * ((1 - u) * p0 + u * p1) + v * ((1 - u) * p3 + u * p2) + d[..., None] * n
        return lastra(nome, U, V, dep, col, posa, 0.15, ruvido=0.85)

    def anello(self, nome, tipo_s, cx, cy, z0, r_est, h, seme, du=0.008, ful=0.0, extra=None, dentro=False):
        """Muro curvo (cilindro aperto) di raggio r_est, alto h: fornaci, forni, pozzetti. dentro=True: faccia verso il centro."""
        L = 2 * math.pi * r_est; U, V, dep, col = self.superficie(tipo_s, L, h, seme, du)
        col = self.fuliggine(U, V, col, ful, seme + 9)
        if extra: dep, col = extra(U, V, dep, col)
        s = -1.0 if dentro else 1.0
        def posa(U_, V_, d):
            a = U_ / r_est; rr = r_est + s * d
            return np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a) * (1 if not dentro else 1), z0 + V_], -1)
        return lastra(nome, U, V, dep, col, posa, 0.2, ruvido=0.85)

    def cupola(self, nome, tipo_s, cx, cy, z0, r, h, seme, du=0.008, ful=0.0, extra=None, bocca=None, davanti=-math.pi / 2):
        """Calotta (forni a cupola). La trama si stende come la buccia d'arancia (proiezione sinusoidale): ogni riga V copre
        il suo parallelo per la lunghezza vera (2πr·cosθ), così i conci non si schiacciano verso la cima; la cucitura sta
        dietro (opposta a «davanti»). bocca=(angolo, mezza_larghezza_rad, alta_m) toglie la bocca."""
        Lu = 2 * math.pi * r; Lv = math.pi / 2 * max(r, h)
        U, V, dep, col = self.superficie(tipo_s, Lu, Lv, seme, du)
        col = self.fuliggine(U, V, col, ful, seme + 9)
        if extra: dep, col = extra(U, V, dep, col)
        t = V / Lv * (math.pi / 2); ct = np.maximum(np.cos(t), 1e-3)
        a = davanti + (U - Lu / 2) / (r * ct)
        m = np.abs(U - Lu / 2) <= math.pi * r * ct + du
        if bocca:
            ab, wb, hb = bocca; da = np.angle(np.exp(1j * (a - ab)))
            m = m & ~((np.abs(da) < wb) & (h * np.sin(t) < hb))
        def posa(U_, V_, d):
            t_ = V_ / Lv * (math.pi / 2); c_ = np.maximum(np.cos(t_), 1e-3)
            a_ = davanti + np.clip((U_ - Lu / 2) / (r * c_), -math.pi, math.pi)
            return np.stack([cx + (r + d) * np.cos(t_) * np.cos(a_), cy + (r + d) * np.cos(t_) * np.sin(a_), z0 + (h + d) * np.sin(t_)], -1)
        return lastra(nome, U, V, dep, col, posa, 0.2, maschera=m, ruvido=0.85)


# ----------------------------------------------------------------------------- solidi con rifusione (legno.py)
def materiale_vertici(L_, nome, colore, ruvido=0.6, metallo=0.0, emissione=0.0):
    """Materiale a colore dei vertici (attributo «Col»), per cuoio, ferro, carbone, acqua."""
    import bpy
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    if emissione:
        nt.links.new(a.outputs["Color"], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = emissione
    return m


def colora(o, c):
    at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(c, 0, 1), np.ones((len(c), 1))], 1).ravel())


def solido(LG, nome, bm, voxel, colore_fn, materiale, posa=None, smusso=0.0, spigoli=0.0, seme=0, locale=None):
    """Solido rifuso a voxel e dipinto per vertice con colore_fn(P, N, k) (cuoio, ferro, pietra, carbone):
    stessa catena di legno.pezzo (forma → usura → superficie → montaggio) ma col colore dato."""
    import bpy
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    if smusso:
        b = o.modifiers.new("smusso", "BEVEL"); b.width = smusso; b.segments = 2; b.limit_method = "ANGLE"; LG.applica(o)
    if voxel:
        r = o.modifiers.new("rifondi", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; LG.applica(o)
    if locale:
        P, N = LG.leggi(o); LG.scrivi(o, locale(P.copy(), N))
    if spigoli: LG.spigoli_irregolari(o, spigoli, seme)
    P, N, k = LG.curvatura(o); colora(o, colore_fn(P, N, k))
    if posa: P, N = LG.leggi(o); LG.scrivi(o, posa(P.copy()))
    o.data.materials.append(materiale); o.data.shade_smooth(); return o


def ruota(P, asse, ang):
    """Rotazione di punti attorno a un asse per l'origine (asse: 'x' | 'y' | 'z')."""
    c, s = math.cos(ang), math.sin(ang); Q = P.copy()
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[asse]
    Q[:, i] = c * P[:, i] - s * P[:, j]; Q[:, j] = s * P[:, i] + c * P[:, j]; return Q


def posa_rt(ang_z=0.0, sposta=(0, 0, 0), ang_x=0.0, ang_y=0.0):
    def f(P):
        Q = P
        if ang_x: Q = ruota(Q, "x", ang_x)
        if ang_y: Q = ruota(Q, "y", ang_y)
        if ang_z: Q = ruota(Q, "z", ang_z)
        return Q + np.asarray(sposta, float)
    return f


def tubo(punti, raggio, lati=8):
    """Tubo (bmesh) lungo una polilinea 3D: catene, verghe, manici, tenaglie."""
    import bmesh
    P = np.asarray(punti, float); bm = bmesh.new(); anelli = []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-12
        a = np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        r = raggio[i] if hasattr(raggio, "__len__") else raggio
        anelli.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / lati) * a + math.sin(2 * math.pi * k / lati) * b)) for k in range(lati)])
    for A, B in zip(anelli[:-1], anelli[1:]):
        for k in range(lati): bm.faces.new((A[k], A[(k + 1) % lati], B[(k + 1) % lati], B[k]))
    bm.faces.new(list(reversed(anelli[0]))); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def sasso(r, seme, schiaccia=(1, 1, 1), sub=2):
    """Pezzo irregolare (carbone, pietra del bordo, scoria): icosfera deformata con rumore a valori."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    g = np.random.default_rng(seme); d = g.normal(size=(6, 3)); ph = g.uniform(0, 6.28, 6)
    for v in bm.verts:
        p = np.array(v.co); u = p / (np.linalg.norm(p) + 1e-9)
        f = 1 + 0.22 * sum(math.sin(4 * (u @ d[k]) + ph[k]) for k in range(6)) / 3
        v.co = tuple(u * r * f * np.asarray(schiaccia))
    return bm


def unisci_maglie(oggetti, nome):
    """Unisce più oggetti della stessa materia in uno solo (meno oggetti nel set)."""
    import bpy
    oggetti = [o for o in oggetti if o is not None]
    if not oggetti: return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in oggetti: o.select_set(True)
    bpy.context.view_layer.objects.active = oggetti[0]; bpy.ops.object.join(); oggetti[0].name = nome; return oggetti[0]


def doghe(cx, cy, r0, r1, h, n, seme, z0=0.0, spess=0.022, rigonfia=0.0):
    """Doghe di un recipiente (tino, mezza botte, tinozza): una lista di bmesh, una per doga, con un filo di fessura."""
    import bmesh
    g = np.random.default_rng(seme); out = []
    for i in range(n):
        a0 = 2 * math.pi * i / n + 0.004; a1 = 2 * math.pi * (i + 1) / n - 0.004; bm = bmesh.new(); anelli = []
        for t in np.linspace(0, 1, 7):
            r = r0 + (r1 - r0) * t + rigonfia * math.sin(math.pi * t); z = z0 + h * t
            row = []
            for a in np.linspace(a0, a1, 4):
                for rr in (r, r - spess):
                    row.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
            anelli.append(row)
        V = [[bm.verts.new(p) for p in row] for row in anelli]
        for A, B in zip(V[:-1], V[1:]):
            for k in range(3):
                for s in (0, 1):       # esterno, interno
                    a, b = 2 * k + s, 2 * (k + 1) + s
                    bm.faces.new((A[a], A[b], B[b], B[a]) if s == 0 else (A[b], A[a], B[a], B[b]))
            bm.faces.new((A[0], B[0], B[1], A[1])); bm.faces.new((A[7], A[6], B[6], B[7]))
        for row in (V[0], V[-1]):
            for k in range(3): bm.faces.new((row[2 * k], row[2 * k + 1], row[2 * k + 3], row[2 * k + 2]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); out.append(bm)
    return out


def aggancio(ingombro, appoggio="muro", canna=None, lavoro=1.3, **altro):
    """Voce «aggancio» che gli edifici speciali leggono (accordo col thread degli edifici, 25/12)."""
    a = {"ingombro_m": [round(float(x), 3) for x in ingombro], "appoggio": appoggio, "origine": "centro della faccia posteriore a terra, y negativo verso chi guarda",
         "spazio_di_lavoro_m": round(float(lavoro), 2), "canna": canna}
    a.update(altro); return a


def trave(L, y, z, x0=0.0, centrata=False, rastremata=1.0):
    """Trave/asse squadrata lungo X (da x0 a x0+L, o centrata), sezione y × z centrata; rastremata<1 restringe la punta."""
    import bmesh
    if centrata: x0 = -L / 2
    bm = bmesh.new(); vs = []
    for i, x in enumerate((x0, x0 + L)):
        k = 1.0 if i == 0 else rastremata
        vs.append([bm.verts.new((x, a * y * k / 2, b * z * k / 2)) for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    A, B = vs
    for i in range(4): bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
    bm.faces.new(list(reversed(A))); bm.faces.new(B)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def trave_fra(a, b, y, z):
    """Trave da punto a punto b (sezione y × z): torna (bmesh, posa)."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = float(np.linalg.norm(d))
    yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
    return trave(L, y, z), (lambda P: ruota(ruota(P, "y", -pit), "z", yaw) + a)


# ----------------------------------------------------------------------------- sacchi di tela (forgia, mulino, forno)
def sacco_bm(R, H, seme, grumi=0.0, pieghe=11, collo=True, schiaccia=1.0):
    """Sacco di tela ritto, pieno: fondo tondo e afflosciato, corpo un po' più largo in basso (il contenuto cede),
    spalla che si stringe nelle grinze verso il collo legato, orecchie di tela sopra la legatura (sacchi veri di
    grano e carbone). grumi>0: contenuto a pezzi (carbone, grano in chicchi grossi) che bozza la tela.
    Maglia fitta senza rifusione: la rifusione a voxel dava la tela «a squame» (set della forgia del 25/12)."""
    import bmesh
    g = np.random.default_rng(seme); lati = 56; nz = 46
    fasi = g.uniform(0, 6.283, 4); Rn = R * 0.16
    t_spalla, t_collo = (0.62, 0.86) if collo else (0.8, 1.0)
    bm = bmesh.new(); anelli = []; th = np.linspace(0, 2 * math.pi, lati, endpoint=False)
    for i in range(nz):
        t = i / (nz - 1)
        if t < 0.1: r = R * (0.25 + 0.75 * math.sin(t / 0.1 * math.pi / 2)) * 1.06; z = H * 0.1 * (1 - math.cos(t / 0.1 * math.pi / 2)) * 0.6
        elif t < t_spalla: r = R * (1.06 - 0.12 * (t - 0.1) / (t_spalla - 0.1)); z = H * (0.06 + 0.94 * (t - 0.1) / (t_collo - 0.1) * 0.86)
        elif t < t_collo:
            u = (t - t_spalla) / (t_collo - t_spalla); r = Rn + (R * 0.94 - Rn) * (1 - u) ** 1.6
            z = H * (0.06 + 0.94 * (t - 0.1) / (t_collo - 0.1) * 0.86) + H * 0.1 * u
        else:
            u = (t - t_collo) / max(1 - t_collo, 1e-6); r = Rn * (0.9 + 0.9 * u ** 0.8); z = H * 0.96 + H * 0.16 * u
        # grinze: crescono verso il collo, fitte e irregolari sulle orecchie
        a_p = 0.0 if t < 0.45 else (0.03 * R * smooth(0.45, t_collo, t) if t < t_collo else 0.45 * Rn)
        fase = fasi[0] + 0.8 * math.sin(3 * t + fasi[1])
        onda = np.sin(pieghe * th + fase) + 0.5 * np.sin(pieghe * 1.7 * th + fasi[2]) * smooth(0.5, 1, t)
        rr_ = r + a_p * onda
        # il contenuto fa pancia da un lato e cede (sacco poggiato, non tornito)
        rr_ = rr_ * (1 + 0.07 * smooth(0.1, 0.5, t) * (1 - smooth(0.55, t_collo, t)) * np.cos(th - fasi[3]))
        x, y = rr_ * np.cos(th), rr_ * np.sin(th) * schiaccia
        anelli.append([bm.verts.new((float(x[k]), float(y[k]), float(z))) for k in range(lati)])
    for A, B in zip(anelli[:-1], anelli[1:]):
        for k in range(lati): bm.faces.new((A[k], A[(k + 1) % lati], B[(k + 1) % lati], B[k]))
    bm.faces.new(list(reversed(anelli[0])))
    if grumi > 0:
        P = np.array([v.co[:] for v in bm.verts]); c = P[:, :2].copy(); n = np.linalg.norm(c, axis=1, keepdims=True) + 1e-9
        b = np.zeros(len(P))
        for k in range(14):                       # bozze dei pezzi dentro: cupolette sparse, non rumore fine
            p0 = np.array([g.uniform(-1, 1) * R, g.uniform(-1, 1) * R, g.uniform(0.1, 0.8) * H]); s = g.uniform(0.25, 0.45) * R
            d = np.linalg.norm((P - p0) * [1, 1, 0.8], axis=1); b += np.exp(-(d / s) ** 2)
        tz = P[:, 2] / H; b *= (tz < 0.85) * grumi * 0.05 * R
        P[:, :2] += (c / n) * b[:, None]
        for v, p in zip(bm.verts, P): v.co = tuple(p)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def legatura_bm(R, H, collo_z=None):
    """Spago avvolto due volte attorno al collo del sacco (stessa misura di sacco_bm)."""
    import bmesh
    Rn = R * 0.16; z = H * 0.955 if collo_z is None else collo_z; out = bmesh.new()
    for j in range(2):
        pts = [((Rn * 1.02 + 0.004) * math.cos(a), (Rn * 1.02 + 0.004) * math.sin(a), z + 0.012 * j + 0.004 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
        t = tubo(pts, 0.0045, 6); me_ = None
        import bpy
        me_ = bpy.data.meshes.new("_lg"); t.to_mesh(me_); t.free(); out.from_mesh(me_); bpy.data.meshes.remove(me_)
    return out

def colore_tela(tinta_srgb, seme, sporco=None, sporco_forza=0.0, polvere=None, polvere_forza=0.0):
    """Tela di canapa: trama fine a quadretti, fili un po' più chiari, grinze scure nei cavi, cucitura verticale,
    sporco dal basso (sporco) e polvere sui rilievi e sopra (farina, carbone)."""
    from legno import rumore, mescola
    T = lin(np.asarray(tinta_srgb, float))
    def f(P, N, k):
        a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
        trama = 0.5 + 0.5 * np.sign(np.sin(a * 180) * np.sin(z * 2 * math.pi / 0.006))
        c = np.repeat(T[None], len(P), 0) * (0.93 + 0.07 * trama)[:, None] * (1 + 0.08 * rumore(P, 9, 4, seme))[:, None]
        c = mescola(c, np.clip(k * 7, 0, 1), T * 0.55, 0.8)                     # grinze
        cuc = np.exp(-((np.angle(np.exp(1j * (a - 0.3)))) / 0.02) ** 2)          # cucitura
        c = c * (1 - 0.25 * cuc)[:, None]
        if sporco is not None and sporco_forza:
            c = mescola(c, smooth(0.18, 0.0, z) * (0.6 + 0.4 * rumore(P, 14, 3, seme + 1)), lin(np.asarray(sporco)), sporco_forza)
        if polvere is not None and polvere_forza:
            m = np.clip(N[:, 2], 0, 1) ** 1.5 * 0.7 + 0.3 * np.clip(-k * 6, 0, 1)
            c = mescola(c, m * (0.6 + 0.4 * smooth(-0.3, 0.6, rumore(P, 7, 3, seme + 2))), lin(np.asarray(polvere)), polvere_forza)   # velo, non chiazze
        return c
    return f


# ----------------------------------------------------------------------------- vasellame tornito (tornio, fornace, 25/12)
def giro_bm(contorno, lati=48):
    """Superficie girata attorno a z da un contorno [(r, z), …] (aperto o chiuso), senza tappi n-goni."""
    import bmesh
    bm = bmesh.new(); m = len(contorno); aa = np.linspace(0, 2 * math.pi, lati, endpoint=False)
    V = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in contorno] for a in aa]
    for i in range(lati):
        A, B = V[i], V[(i + 1) % lati]
        for j in range(m - 1): bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def profilo_vaso(forma, s=1.0):
    """Profilo esterno (r, z) dal piede all'orlo delle forme di villaggio (olla, brocca, catino, scodella); s = scala."""
    if forma == "olla":
        H = 0.24 * s; Rb = 0.065 * s; Rp = 0.12 * s; Rc = 0.085 * s
        return [(Rb, 0), (Rb * 1.25, 0.03 * s), (Rp, H * 0.45), (Rp * 0.95, H * 0.62), (Rc, H * 0.86), (Rc * 0.95, H * 0.9), (Rc * 1.12, H * 0.97), (Rc * 1.14, H)]
    if forma == "brocca":
        H = 0.3 * s; Rb = 0.06 * s; Rp = 0.1 * s; Rc = 0.042 * s
        return [(Rb, 0), (Rb * 1.3, 0.04 * s), (Rp, H * 0.42), (Rp * 0.9, H * 0.6), (Rc, H * 0.82), (Rc * 0.95, H * 0.88), (Rc * 1.15, H)]
    if forma == "catino":
        H = 0.12 * s; Rb = 0.1 * s; Rc = 0.2 * s
        return [(Rb, 0), (Rb * 1.1, 0.01 * s), (Rc * 0.9, H * 0.75), (Rc, H * 0.92), (Rc * 1.06, H)]
    H = 0.07 * s; Rb = 0.04 * s; Rc = 0.085 * s
    return [(Rb, 0), (Rb * 1.15, 0.008 * s), (Rc * 0.92, H * 0.8), (Rc, H)]


def vaso_bm(forma, s=1.0, spess=0.006, lati=36):
    """Vaso con parete spessa spess (fuori, orlo arrotondato, dentro, fondo): torna (bmesh, profilo)."""
    pr = profilo_vaso(forma, s)
    est = [(0.0, 0.0)] + pr; inn = [(max(r - spess, 0.002), z) for (r, z) in reversed(pr)]
    inn = inn[:1] + [(r, max(z, spess)) for (r, z) in inn[1:]] + [(0.0, spess)]
    return giro_bm(est + [(pr[-1][0] - spess / 2, pr[-1][1] + spess * 0.35)] + inn, lati), pr
