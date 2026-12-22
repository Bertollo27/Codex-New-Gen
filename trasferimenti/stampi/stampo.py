# STAMPO DI SUPERFICIE (Nico 22/12 02:59): la griglia fa da stampo sulla superficie di altri modelli. Si prendono tanti
# pezzi di stoffa/cuoio (dove il riconoscitore li ha marcati sicuri), ognuno su una griglia regolare: la superficie resta
# invariata (si registra il rilievo rispetto alla sua forma media), poi altrove diventa massa e si ricompone sul nostro uomo.
# Solo numpy (gira col python del Blender NG). Legge il .glb da sé, nell'ordine dei triangoli del Banco (come three.js).
# Uso: python stampo.py <modello.glb> <etichette.npz> <tipo[,tipo]> <cartella uscita> [quanti=24]
import sys, os, json, struct, math
import numpy as np
GLB, ETI, TIPI, OUT = sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4]
QUANTI = int(sys.argv[5]) if len(sys.argv) > 5 else 24
os.makedirs(OUT, exist_ok=True)
R_PEZZO, N_GRIGLIA, SIC_MIN, ALTEZZA = float(os.environ.get('R_PEZZO', 0.10)), 64, 30, 1.80        # metà lato 10 cm, 64×64 celle (3 mm), statura riportata a 1,80 m

# ---------- glb ----------
b = open(GLB, 'rb').read(); assert b[:4] == b'glTF'
n0 = struct.unpack('<I', b[12:16])[0]; js = json.loads(b[20:20 + n0]); p = 20 + n0
n1 = struct.unpack('<I', b[p:p + 4])[0]; blob = b[p + 8:p + 8 + n1]
TIP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = js['accessors'][i]; bv = js['bufferViews'][a['bufferView']]; dt = np.dtype(TIP[a['componentType']]); n = NC[a['type']]
    st = bv.get('byteStride') or dt.itemsize * n; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    if st == dt.itemsize * n: return np.frombuffer(blob, dt, count=a['count'] * n, offset=off).reshape(a['count'], n).astype(np.float64 if dt == np.float32 else np.int64)
    raw = np.frombuffer(blob, np.uint8, count=st * a['count'], offset=off).reshape(a['count'], st)[:, :dt.itemsize * n]
    return raw.copy().view(dt).reshape(a['count'], n).astype(np.float64 if dt == np.float32 else np.int64)
def locale(nd):
    if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
    M = np.eye(4); t = nd.get('translation', [0, 0, 0]); r = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1])
    x, y, z, w = r; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
TRI = []
def visita(i, P):
    nd = js['nodes'][i]; M = P @ locale(nd)
    if 'mesh' in nd:
        for pr in js['meshes'][nd['mesh']]['primitives']:
            pos = acc(pr['attributes']['POSITION']); idx = acc(pr['indices']).ravel() if 'indices' in pr else np.arange(len(pos))
            q = pos @ M[:3, :3].T + M[:3, 3]; TRI.append(q[idx.reshape(-1, 3)])
    for c in nd.get('children', []): visita(c, M)
for r in js['scenes'][js.get('scene', 0)]['nodes']: visita(r, np.eye(4))
TRI = np.concatenate(TRI)                                    # (nt, 3 vertici, 3) in metri, Y su (glTF)
if ETI == 'tutto':                                          # file che è già un pezzo solo (es. uno stivale): niente etichette, niente scala
    lab = np.zeros(len(TRI), np.uint8); sic = np.full(len(TRI), 100, np.uint8); tipi = [TIPI[0]]; ALTEZZA = None
else:
    E = np.load(ETI); lab, sic, tipi = E['lab'], E['sic'], list(E['tipi'])
assert len(lab) == len(TRI), f'facce {len(TRI)} ≠ etichette {len(lab)}: ordine diverso'
y0, y1 = TRI[..., 1].min(), TRI[..., 1].max(); k = ALTEZZA / (y1 - y0) if ALTEZZA else 1.0; TRI = (TRI - [0, y0, 0]) * k
cx, cz = np.median(TRI[..., 0]), np.median(TRI[..., 2])
C = TRI.mean(1); Nf = np.cross(TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]); Af = np.linalg.norm(Nf, axis=1) / 2; Nf /= np.maximum(2 * Af, 1e-12)[:, None]

def sfoca(a, s):
    # sfocatura gaussiana separabile (solo numpy)
    r = int(3 * s); x = np.arange(-r, r + 1); g = np.exp(-x ** 2 / (2 * s * s)); g /= g.sum()
    a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), g, 'valid'), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), g, 'valid'), 1, a)

indice = []
for tipo in TIPI:
    T_ = tipi.index(tipo); sel = np.nonzero((lab == T_) & (sic >= SIC_MIN))[0]
    if len(sel) < 500: print(tipo, 'pochi triangoli sicuri:', len(sel)); continue
    # semi lontani fra loro (campionamento del punto più lontano), pesati sull'area
    rng = np.random.default_rng(1); cand = sel[rng.choice(len(sel), min(len(sel), 20000), replace=False, p=Af[sel] / Af[sel].sum())]
    # solo semi DENTRO la zona del tipo (il punto più lontano sceglie i bordi): quota del tipo entro 10 cm ≥ 70%
    from_kd = None
    try:
        from scipy.spatial import cKDTree; kd = cKDTree(C)
        quota = np.array([(lab[kd.query_ball_point(C[s_], R_PEZZO)] == T_).mean() for s_ in cand[:6000]])
    except ImportError:
        quota = np.array([(lab[np.linalg.norm(C - C[s_], axis=1) < R_PEZZO] == T_).mean() for s_ in cand[:1500]])
    cand = cand[:len(quota)][quota >= 0.7]
    if len(cand) == 0: print(tipo, 'nessun seme interno'); continue
    semi = [cand[0]]; dmin = np.linalg.norm(C[cand] - C[cand[0]], axis=1)
    while len(semi) < QUANTI * 3 and dmin.max() > R_PEZZO * 0.6:
        j = int(np.argmax(dmin)); semi.append(cand[j]); dmin = np.minimum(dmin, np.linalg.norm(C[cand] - C[cand[j]], axis=1))
    fatti = 0; scarti = {}
    for s0 in semi:
        if fatti >= QUANTI: break
        c = C[s0]; tutti = np.nonzero(np.linalg.norm(C - c, axis=1) < R_PEZZO * 1.2)[0]; vic = tutti[lab[tutti] == T_]
        if Af[vic].sum() < Af[tutti].sum() * 0.5: scarti['buchi']=scarti.get('buchi',0)+1; continue       # pezzo troppo pieno di buchi
        # piano medio e verso fuori (lontano dall'asse del corpo)
        P = C[vic]; w = Af[vic]; m = (P * w[:, None]).sum(0) / w.sum(); U, S_, Vt = np.linalg.svd((P - m) * np.sqrt(w)[:, None], full_matrices=False)
        n = Vt[2]; fuori = np.array([m[0] - cx, 0, m[2] - cz])
        if (Nf[vic] * w[:, None]).sum(0) @ n < 0: n = -n
        giu = np.array([0, -1.0, 0]) - n[1] * n * -1 if False else np.array([0, -1.0, 0]) + n[1] * n   # giù proiettato sul piano
        if np.linalg.norm(giu) < 0.3: scarti['orizz']=scarti.get('orizz',0)+1; continue                       # pezzo orizzontale (spalle, punta): lo stampo non ha verso
        e2 = giu / np.linalg.norm(giu); e1 = np.cross(e2, n)          # griglia: righe = verso il basso (caduta)
        # proiezione dei triangoli e rasterizzazione: per ogni cella il punto più in fuori (superficie esterna)
        Q = TRI[tutti] - m; u = Q @ e1; v = Q @ e2; h = Q @ n; mio = lab[tutti] == T_
        Mio = np.zeros((N_GRIGLIA, N_GRIGLIA), bool)
        cel = 2 * R_PEZZO / N_GRIGLIA; H = np.full((N_GRIGLIA, N_GRIGLIA), -np.inf)
        for t in range(len(tutti)):
            us, vs, hs = (u[t] + R_PEZZO) / cel, (v[t] + R_PEZZO) / cel, h[t]
            i0, i1 = int(max(0, math.floor(vs.min()))), int(min(N_GRIGLIA - 1, math.ceil(vs.max())))
            j0, j1 = int(max(0, math.floor(us.min()))), int(min(N_GRIGLIA - 1, math.ceil(us.max())))
            if i0 > i1 or j0 > j1: continue
            ii, jj = np.mgrid[i0:i1 + 1, j0:j1 + 1]; px, py = jj + 0.5, ii + 0.5
            d = (vs[1] - vs[2]) * (us[0] - us[2]) + (us[2] - us[1]) * (vs[0] - vs[2])
            if abs(d) < 1e-12: continue
            a = ((vs[1] - vs[2]) * (px - us[2]) + (us[2] - us[1]) * (py - vs[2])) / d
            bb = ((vs[2] - vs[0]) * (px - us[2]) + (us[0] - us[2]) * (py - vs[2])) / d; cc = 1 - a - bb
            ok = (a >= -1e-6) & (bb >= -1e-6) & (cc >= -1e-6)
            z = a * hs[0] + bb * hs[1] + cc * hs[2]
            ii, jj, z = ii[ok], jj[ok], z[ok]; meglio = z > H[ii, jj]
            H[ii[meglio], jj[meglio]] = z[meglio]; Mio[ii[meglio], jj[meglio]] = mio[t]
        pieno = np.isfinite(H)
        if pieno.mean() < 0.8 or Mio[pieno].mean() < 0.85: scarti['pieno']=scarti.get('pieno',0)+1; continue
        Hf = np.where(pieno, H, np.nanmedian(np.where(pieno, H, np.nan)))
        base = sfoca(Hf, 10)                                          # forma media (3 cm): lo stampo tiene il rilievo sopra
        ril = np.where(pieno, Hf - base, 0)
        if np.abs(ril).max() > 0.06: scarti['scavalca']=scarti.get('scavalca',0)+1; continue                         # pezzo che scavalca altro (bordo, braccio davanti)
        gy, gx = np.gradient(sfoca(ril, 1.5)); Jxx, Jyy, Jxy = (gx * gx).mean(), (gy * gy).mean(), (gx * gy).mean()
        ang = 0.5 * math.degrees(math.atan2(2 * Jxy, Jxx - Jyy))        # verso del gradiente; le pieghe corrono a 90°
        coer = math.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2) / max(Jxx + Jyy, 1e-12)
        nome = f'{(os.path.splitext(os.path.basename(GLB))[0] if ETI == "tutto" else os.path.basename(ETI).split(".")[0])}-{tipo}-{fatti:02d}'
        np.savez_compressed(os.path.join(OUT, nome + '.npz'), rilievo=ril.astype(np.float16), pieno=pieno, cella=cel,
                            altezza_y=float(c[1]), normale_y=float(n[1]), pieghe_gradi=90 + ang, coerenza=coer)
        indice.append({'nome': nome, 'tipo': tipo, 'altezza_m': round(float(c[1]), 3), 'rilievo_rms_mm': round(float(ril[pieno].std() * 1000), 2),
                       'rilievo_max_mm': round(float(np.abs(ril).max() * 1000), 1), 'pieghe_gradi_dal_basso': round(90 + ang, 1), 'coerenza': round(coer, 2)})
        fatti += 1
    print(tipo, 'stampi', fatti, 'da', len(semi), 'semi', scarti, flush=True)
json.dump({'modello': os.path.basename(GLB), 'scala': k, 'stampi': indice}, open(os.path.join(OUT, 'indice.json'), 'w'), indent=1, ensure_ascii=False)
print('fatto', OUT, len(indice))
