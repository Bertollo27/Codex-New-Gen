"""TAGLIO NEL SOLCO: separa un pezzo da un modello 3D in blocco unico, seguendo il solco fra il pezzo e il suo vicino.

Prova riuscita sullo stivale sinistro di Harley (Nico 21/12/2026). Vedi LEGGIMI.md.

1. Prende i triangoli della regione e i loro vicini per lato.
2. Taglio minimo sul grafo dei triangoli fra due semi («dentro» = il pezzo, «fuori» = il vicino): tagliare un lato costa
   la sua lunghezza, ma quasi niente dove la superficie fa un solco.
3. Bordo liscio: il dentro/fuori si sfuma sui vertici e si taglia a 0,5 dividendo i triangoli del bordo; superficie e
   UV non si spostano.
4. Scrive <uscita>.glb (il pezzo, con la trama originale), <uscita>.bin (un byte per triangolo del modello, nell'ordine
   del Banco, 1 = pezzo; prima della divisione del bordo) e <uscita>.json (le misure).

Coordinate: metri, Z in alto, base del modello a z = 0, faccia verso -Y, x positiva = sinistra della figura.
"""
import argparse
import json
import os
import struct
import sys
import time

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
from scipy.spatial import cKDTree

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('RICONOSCITORE') or os.path.join(QUI, '..', '..', '..', 'riconoscitore-zone', 'riconoscitore', 'scansione'))
import gltf  # noqa: E402  il lettore del riconoscitore: triangoli nell'ordine del Banco


def nella_scatola(C, scatola):
    """Triangoli col centro dentro la scatola 'x0,x1,y0,y1,z0,z1' (vuoto = senza limite)."""
    p = [s.strip() for s in scatola.split(',')]
    if len(p) != 6:
        raise SystemExit(f'scatola «{scatola}»: servono 6 valori x0,x1,y0,y1,z0,z1 (vuoto = senza limite)')
    s = np.ones(len(C), bool)
    for k in range(3):
        if p[2 * k]:
            s &= C[:, k] > float(p[2 * k])
        if p[2 * k + 1]:
            s &= C[:, k] < float(p[2 * k + 1])
    return s


def seme(C, scatola, file):
    if file:   # un byte per triangolo del modello, diverso da 0 = seme
        b = np.fromfile(file, np.uint8)
        if b.size != len(C):
            raise SystemExit(f'{file}: {b.size} triangoli, il modello ne ha {len(C)}')
        return b != 0
    if not scatola:
        raise SystemExit('manca un seme: serve la scatola o il file')
    return nella_scatola(C, scatola)


def lati(f):
    return np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1)


def taglia(V, F, C, ids, dentro, fuori, forza=6.0, giri=3):
    """Taglio minimo. ids = triangoli della regione; dentro/fuori = maschere su tutto il modello. Torna (maschera, misure)."""
    f, n, c = F[ids], len(ids), C[ids]
    N = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    A = np.linalg.norm(N, axis=1)
    N /= A[:, None] + 1e-20
    e, ti = lati(f), np.tile(np.arange(n), 3)
    k = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
    o = np.argsort(k, kind='stable')
    k, ti, e = k[o], ti[o], e[o]
    g = np.where(k[1:] == k[:-1])[0]
    a, b = ti[g], ti[g + 1]
    L = np.linalg.norm(V[e[g, 0]] - V[e[g, 1]], axis=1)
    # normali lisciate sui vicini, per non seguire il rumore della superficie
    W = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    M = N * A[:, None]
    for _ in range(giri):
        M = M + W @ M
    S = M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20)
    d = c[b] - c[a]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-20

    def solco(X):   # > 0 dove la superficie si piega verso l'interno
        return np.maximum(((X[a] - X[b]) * d).sum(1), 0)
    q = 2 * solco(S) + solco(N)
    # lunghezze in millesimi di millimetro; un minimo dell'1% del lato mediano evita tagli gratis
    cap = np.maximum((L * 1e6 * np.exp(-q * forza)).astype(np.int64) + int(np.median(L) * 1e6 * .01), 1)
    sd, sf = np.where(dentro[ids])[0], np.where(fuori[ids])[0]
    if not len(sd) or not len(sf):
        raise SystemExit(f'semi vuoti nella regione: dentro {len(sd)}, fuori {len(sf)} triangoli')
    if np.intersect1d(sd, sf).size:
        raise SystemExit('i due semi si sovrappongono')
    TANTO = 10 ** 9
    i = np.r_[a, b, np.full(len(sd), n), sf]
    j = np.r_[b, a, sd, np.full(len(sf), n + 1)]
    w = np.r_[cap, cap, np.full(len(sd) + len(sf), TANTO)].clip(0, TANTO).astype(np.int32)
    G = coo_matrix((w, (i, j)), shape=(n + 2, n + 2)).tocsr()
    G.data = G.data.astype(np.int32)
    r = maximum_flow(G, n, n + 1, method='dinic')
    R = (G - r.flow).tocsr()
    R.data[R.data <= 0] = 0
    R.eliminate_zeros()
    vis = np.zeros(n + 2, bool)
    vis[breadth_first_order(R, n, return_predecessors=False)] = True
    s = vis[:n]
    cut = s[a] != s[b]
    sel = np.zeros(len(F), bool)
    sel[ids[s]] = True
    # solco_bordo: 10°, 50°, 90° percentile. Alto = il bordo sta davvero in un solco; vicino a 0 = taglio da guardare
    return sel, {'triangoli_regione': n, 'triangoli_pezzo': int(s.sum()), 'lati_bordo': int(cut.sum()),
                 'solco_bordo': np.percentile(q[cut], [10, 50, 90]).round(3).tolist() if cut.any() else None}


def bordo_liscio(m, V, F, ids, sel, giri=8):
    """Divide i triangoli del bordo lungo una linea liscia. Torna (P, UV, scostamenti in mm dal taglio nel solco)."""
    f, nv = F[ids], len(V)
    e = lati(f)
    W = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
    W.data[:] = 1
    gr = np.asarray(W.sum(1)).ravel()
    num, den = np.zeros(nv), np.zeros(nv)
    for k in range(3):
        np.add.at(num, f[:, k], sel[ids])
        np.add.at(den, f[:, k], 1)
    x = num / np.maximum(den, 1)
    for _ in range(giri):
        x = np.where(gr > 0, .5 * x + .5 * (W @ x) / np.maximum(gr, 1), x)
    x[np.abs(x - .5) < 1e-4] = .5001
    vf = x[f]
    d = vf > .5
    interi, misti = ids[d.all(1)], np.where(d.any(1) & ~d.all(1))[0]
    P, U, linea = [m.v[m.t[interi]].astype(float)], [m.uv[interi].astype(float)], []
    np_, nu = [], []
    for h in misti:
        t = ids[h]
        Pt, Ut, w, po = m.v[m.t[t]].astype(float), m.uv[t].astype(float), vf[h], []
        for i in range(3):
            j = (i + 1) % 3
            if w[i] > .5:
                po.append((Pt[i], Ut[i]))
            if (w[i] > .5) != (w[j] > .5):
                q = (.5 - w[i]) / (w[j] - w[i])
                X = (Pt[i] + q * (Pt[j] - Pt[i]), Ut[i] + q * (Ut[j] - Ut[i]))
                po.append(X)
                linea.append(X[0])
        for k in range(1, len(po) - 1):
            np_.append([po[0][0], po[k][0], po[k + 1][0]])
            nu.append([po[0][1], po[k][1], po[k + 1][1]])
    if np_:
        P.append(np.array(np_))
        U.append(np.array(nu))
    # distanza della linea liscia dal taglio nel solco
    key, tt = e[:, 0].astype(np.int64) * nv + e[:, 1], np.tile(sel[ids], 3)
    o = np.argsort(key, kind='stable')
    g = np.where((key[o][1:] == key[o][:-1]) & (tt[o][1:] != tt[o][:-1]))[0]
    el = e[o][g]
    sco = np.zeros(0)
    if len(el) and linea:
        punti = np.concatenate([V[el[:, 0]] * (1 - q) + V[el[:, 1]] * q for q in np.linspace(0, 1, 9)])
        sco = cKDTree(punti).query(np.array(linea))[0] * 1000
    return np.concatenate(P), np.concatenate(U), sco


def misura(P):
    """Quante parti staccate e quanti bordi aperti ha il pezzo (uno stivale giusto: 1 e 1)."""
    u, inv = np.unique(np.round(P.reshape(-1, 3), 5), axis=0, return_inverse=True)
    f = inv.ravel().reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    nc, _ = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(u),) * 2))
    lato, volte = np.unique(lati(f), axis=0, return_counts=True)
    lib = lato[volte == 1]
    na = 0
    if len(lib):
        vv, i2 = np.unique(lib, return_inverse=True)
        i2 = i2.reshape(-1, 2)
        na, _ = connected_components(coo_matrix((np.ones(len(i2)), (i2[:, 0], i2[:, 1])), shape=(len(vv),) * 2))
    return int(nc), int(na)


def scrivi_glb(file, nome, P, U, modello, quota):
    """Il pezzo come .glb: assi glTF, materiale e trama del primo materiale del modello."""
    pos = np.round(P.reshape(-1, 3), 5)
    _, sal = np.unique(pos, axis=0, return_inverse=True)
    sal = sal.ravel()
    _, pri, inv = np.unique(np.c_[sal, np.round(U.reshape(-1, 2) * 1e6).astype(np.int64)], axis=0, return_index=True, return_inverse=True)
    N = np.repeat(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), 3, 0)
    vn = np.zeros((sal.max() + 1, 3))
    np.add.at(vn, sal, N)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-20
    p, no = P.reshape(-1, 3)[pri], vn[sal[pri]]
    pg = np.c_[p[:, 0], p[:, 2] + quota, -p[:, 1]].astype('<f4')
    parti = [pg.tobytes(), np.c_[no[:, 0], no[:, 2], -no[:, 1]].astype('<f4').tobytes(),
             U.reshape(-1, 2)[pri].astype('<f4').tobytes(), inv.ravel().astype('<u4').tobytes()]
    J = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': nome}],
         'meshes': [{'name': nome, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3}]}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(pg), 'type': 'VEC3', 'min': pg.min(0).tolist(), 'max': pg.max(0).tolist()},
                       {'bufferView': 1, 'componentType': 5126, 'count': len(pg), 'type': 'VEC3'},
                       {'bufferView': 2, 'componentType': 5126, 'count': len(pg), 'type': 'VEC2'},
                       {'bufferView': 3, 'componentType': 5125, 'count': int(inv.size), 'type': 'SCALAR'}]}
    g, buf = gltf._leggi(modello)
    bt = (g.get('materials') or [{}])[0].get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if bt and 'bufferView' in g['images'][g['textures'][bt['index']].get('source', 0)]:
        im = g['images'][g['textures'][bt['index']].get('source', 0)]
        bv = g['bufferViews'][im['bufferView']]
        o = bv.get('byteOffset', 0)
        parti.append(bytes(buf[bv.get('buffer', 0)][o:o + bv['byteLength']]))
        J['materials'] = [{'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .8, 'baseColorTexture': {'index': 0}}}]
        J['textures'], J['images'] = [{'source': 0}], [{'mimeType': im['mimeType'], 'bufferView': 4}]
        J['meshes'][0]['primitives'][0]['material'] = 0
    J['bufferViews'], blob = [], b''
    for q in parti:
        J['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(q)})
        blob += q + b'\0' * (-len(q) % 4)
    J['buffers'] = [{'byteLength': len(blob)}]
    j = json.dumps(J).encode()
    j += b' ' * (-len(j) % 4)
    with open(file, 'wb') as fh:
        fh.write(b'glTF' + struct.pack('<II', 2, 28 + len(j) + len(blob)) + struct.pack('<I', len(j)) + b'JSON' + j + struct.pack('<I', len(blob)) + b'BIN\0' + blob)


def main():
    a = argparse.ArgumentParser(description='Separa un pezzo lungo il solco')
    a.add_argument('modello')
    a.add_argument('uscita', help='percorso senza estensione')
    a.add_argument('--regione', default=',,,,,', help='scatola x0,x1,y0,y1,z0,z1: il pezzo e il suo vicino')
    a.add_argument('--dentro', help='scatola sicuramente nel pezzo')
    a.add_argument('--fuori', help='scatola sicuramente nel vicino')
    a.add_argument('--dentro-file', help='al posto della scatola: un byte per triangolo del modello')
    a.add_argument('--fuori-file')
    a.add_argument('--forza', type=float, default=6, help='quanto il taglio cerca il solco')
    a.add_argument('--giri-normali', type=int, default=3)
    a.add_argument('--giri-bordo', type=int, default=8)
    a.add_argument('--quota-base', type=float, default=0, help='Y minima del modello originale, per rimettere il pezzo al suo posto')
    a.add_argument('--nome', default='pezzo')
    x = a.parse_args()
    t0 = time.time()
    m = gltf.carica(x.modello)
    V, F, C = m.unici.astype(float), m.saldati, m.v[m.t].mean(1)
    ids = np.where(nella_scatola(C, x.regione))[0]
    sel, mis = taglia(V, F, C, ids, seme(C, x.dentro, x.dentro_file), seme(C, x.fuori, x.fuori_file), x.forza, x.giri_normali)
    P, U, sco = bordo_liscio(m, V, F, ids, sel, x.giri_bordo)
    parti, bordi = misura(P)
    mis.update(triangoli_dopo_il_bordo=len(P), parti=parti, bordi_aperti=bordi, secondi=round(time.time() - t0, 1))
    if len(sco):
        mis['scostamento_mm'] = {'medio': round(float(sco.mean()), 2), 'p95': round(float(np.percentile(sco, 95)), 2), 'max': round(float(sco.max()), 2)}
    sel.astype(np.uint8).tofile(x.uscita + '.bin')
    scrivi_glb(x.uscita + '.glb', x.nome, P, U, x.modello, x.quota_base)
    with open(x.uscita + '.json', 'w', encoding='utf-8') as fh:
        json.dump(mis, fh, ensure_ascii=False, indent=1)
    print(json.dumps(mis, ensure_ascii=False))


if __name__ == '__main__':
    main()
