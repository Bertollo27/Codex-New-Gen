"""Legge un .glb (o .gltf) senza Blender, con i triangoli GIÀ nell'ordine del Banco.

Ordine del Banco (triangoliMondo, three.js): nodi della scena in ordine di visita, per ogni maglia le primitive in ordine,
per ogni primitiva i triangoli negli indici del file. Assi come carica.py dello studio dei pezzi: glTF ha Y in alto,
qui Z in alto (x, −z, y) e la base del modello a z = 0, in metri.
"""
import base64
import io
import json
import os
from urllib.parse import unquote

import numpy as np
from PIL import Image

TIPI = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
MAX_TRAMA = 2048


class Modello:
    """v (n,3) float32 Z in alto · t (m,3) int32 nell'ordine del Banco · uv (m,3,2) · mat (m,) indice della trama o −1
    · colore (m,3) colore base quando manca la trama · trame [array h×w×3 uint8] · saldati (m,3) vertici saldati · unici (k,3) posizioni saldate."""


def _leggi_glb(percorso):
    with open(percorso, 'rb') as f:
        dati = f.read()
    if dati[:4] != b'glTF':
        raise ValueError('non è un .glb (manca l\'intestazione glTF)')
    pos, js, blob = 12, None, b''
    while pos < len(dati):
        lung, tipo = int.from_bytes(dati[pos:pos + 4], 'little'), dati[pos + 4:pos + 8]
        pezzo = dati[pos + 8:pos + 8 + lung]
        if tipo == b'JSON':
            js = json.loads(pezzo.decode('utf-8'))
        elif tipo == b'BIN\x00':
            blob = pezzo
        pos += 8 + lung
    if js is None:
        raise ValueError('.glb senza parte JSON')
    return js, blob


def _leggi_uri(uri, cartella):
    if uri.startswith('data:'):
        return base64.b64decode(uri.split(',', 1)[1])
    with open(os.path.join(cartella, unquote(uri)), 'rb') as f:
        return f.read()


def _leggi(percorso):
    """(json, [buffer]): .glb con la sua parte binaria, oppure .gltf coi buffer nei file accanto o dentro (data:)."""
    est = os.path.splitext(percorso)[1].lower()
    if est == '.glb':
        js, blob = _leggi_glb(percorso)
        buf = [blob] + [_leggi_uri(b['uri'], os.path.dirname(percorso)) for b in js.get('buffers', [])[1:] if 'uri' in b]
        return js, buf
    if est == '.gltf':
        with open(percorso, encoding='utf-8') as f:
            js = json.load(f)
        return js, [_leggi_uri(b['uri'], os.path.dirname(percorso)) if 'uri' in b else b'' for b in js.get('buffers', [])]
    raise ValueError(f'formato {est or "senza estensione"} non letto dal riconoscitore: serve .glb o .gltf')


def carica(percorso):
    g, buffer = _leggi(percorso)
    usate = set(g.get('extensionsUsed', []))
    for ext in ('KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_meshopt_compression'):
        if ext in usate:
            raise ValueError(f'il modello è compresso ({ext}): il riconoscitore non lo legge, esportalo senza compressione')

    def vista(i):
        bv = g['bufferViews'][i]
        o = bv.get('byteOffset', 0)
        return buffer[bv.get('buffer', 0)][o:o + bv['byteLength']], bv.get('byteStride')

    def accessore(i):
        a = g['accessors'][i]
        dt, n, cnt = np.dtype(TIPI[a['componentType']]), NC[a['type']], a['count']
        if 'bufferView' not in a:
            out = np.zeros((cnt, n), dt)
        else:
            raw, passo = vista(a['bufferView'])
            off = a.get('byteOffset', 0)
            passo = passo or dt.itemsize * n
            if passo == dt.itemsize * n:
                out = np.frombuffer(raw, dt, count=cnt * n, offset=off).reshape(cnt, n)
            else:
                righe = np.frombuffer(raw, np.uint8, count=passo * (cnt - 1) + dt.itemsize * n, offset=off)
                righe = np.concatenate([righe, np.zeros(passo * cnt - righe.size, np.uint8)]).reshape(cnt, passo)
                out = righe[:, :dt.itemsize * n].copy().view(dt).reshape(cnt, n)
        if a.get('sparse'):
            raise ValueError('accessori «sparse» non gestiti')
        if a.get('normalized') and dt != np.float32:
            return out.astype(np.float64) / np.iinfo(dt).max
        return out.astype(np.float64) if dt == np.float32 else out

    def locale(nd):
        if 'matrix' in nd:
            return np.array(nd['matrix'], float).reshape(4, 4).T
        M = np.eye(4)
        x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M[:3, :3] = R * np.array(nd.get('scale', [1, 1, 1]))
        M[:3, 3] = nd.get('translation', [0, 0, 0])
        return M

    # trame: una per immagine usata come colore base
    trame, trama_di_img = [], {}

    def trama_materiale(mi):
        if mi is None:
            return -1, [0.67, 0.67, 0.67]
        m = g['materials'][mi]
        pbr = m.get('pbrMetallicRoughness', {})
        fattore = pbr.get('baseColorFactor', [1, 1, 1, 1])[:3]
        bt = pbr.get('baseColorTexture')
        if not bt:
            return -1, fattore
        tx = g['textures'][bt['index']]
        src = tx.get('source')
        for ext in tx.get('extensions', {}).values():
            src = ext.get('source', src)
        if src is None:
            return -1, fattore
        if src not in trama_di_img:
            im = g['images'][src]
            if 'bufferView' in im:
                raw, _ = vista(im['bufferView'])
            elif 'uri' in im:
                try:
                    raw = _leggi_uri(im['uri'], os.path.dirname(percorso))
                except OSError:
                    return -1, fattore
            else:
                return -1, fattore
            try:
                img = Image.open(io.BytesIO(raw)).convert('RGB')
            except Exception:  # noqa: BLE001  trama illeggibile (ktx2…): si fotografa col colore base
                return -1, fattore
            img.thumbnail((MAX_TRAMA, MAX_TRAMA))
            trama_di_img[src] = len(trame)
            trame.append(np.asarray(img))
        return trama_di_img[src], fattore

    V, T, UV, MAT, COL = [], [], [], [], []
    base = 0

    def visita(i, P):
        nonlocal base
        nd = g['nodes'][i]
        M = P @ locale(nd)
        if 'mesh' in nd:
            for pr in g['meshes'][nd['mesh']]['primitives']:
                if pr.get('mode', 4) != 4:
                    continue  # solo triangoli, come i pezzi che il Banco tocca
                if 'KHR_draco_mesh_compression' in pr.get('extensions', {}):
                    raise ValueError('il modello è compresso (Draco)')
                pos = accessore(pr['attributes']['POSITION'])
                idx = accessore(pr['indices']).ravel().astype(np.int64) if 'indices' in pr else np.arange(len(pos))
                idx = idx[: idx.size // 3 * 3].reshape(-1, 3)
                p = pos @ M[:3, :3].T + M[:3, 3]
                uv = accessore(pr['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in pr['attributes'] else np.zeros((len(pos), 2))
                tr, col = trama_materiale(pr.get('material'))
                V.append(p)
                T.append(idx + base)
                UV.append(uv[idx])
                MAT.append(np.full(len(idx), tr, np.int16))
                COL.append(np.tile(np.array(col, np.float32), (len(idx), 1)))
                base += len(p)
        for c in nd.get('children', []):
            visita(c, M)

    for r in g['scenes'][g.get('scene', 0)]['nodes']:
        visita(r, np.eye(4))
    if not T:
        raise ValueError('nessun triangolo nel modello')
    v = np.concatenate(V)
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]          # glTF Y in alto → Z in alto (come carica.py)
    base = float(v[:, 2].min())
    v[:, 2] -= base
    m = Modello()
    m.v = v.astype(np.float32)
    m.base = base   # quota più bassa del file (Y del glTF): serve a riportare qui i punti dello scheletro del Banco
    m.t = np.concatenate(T).astype(np.int32)
    m.uv = np.concatenate(UV).astype(np.float32)
    m.mat = np.concatenate(MAT)
    m.colore = np.concatenate(COL)
    m.trame = trame
    # vertici saldati per posizione (le cuciture dei glb hanno vertici doppi): servono ai lati in comune
    m.unici, inv = np.unique(np.round(m.v, 5), axis=0, return_inverse=True)
    m.saldati = inv.ravel()[m.t].astype(np.int32)
    return m
