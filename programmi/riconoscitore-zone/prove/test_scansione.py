"""Prove del lavoro «scansione/1» con un modello piccolo scritto qui (.glb e .gltf) e un motore finto.
Le foto le fa la scheda video (moderngl): senza moderngl le prove che fotografano si saltano.
Si lanciano con:  python -m unittest discover -s programmi/riconoscitore-zone/prove
"""
import base64
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from riconoscitore.scansione import gltf  # noqa: E402
from riconoscitore.servizio import Riconoscitore, trova_lavori  # noqa: E402

try:
    from riconoscitore.scansione import foto
    foto.contesto().release()
    GPU = True
except Exception:  # noqa: BLE001
    GPU = False


def modello():
    """Due rettangoli in piedi (glTF: Y in alto), larghi 20 cm: la testa (1,6-1,8 m) e le gambe (0-0,9 m)."""
    p = []
    for y0, y1 in ((1.6, 1.8), (0.0, 0.9)):
        p += [[-0.1, y0, 0], [0.1, y0, 0], [0.1, y1, 0], [-0.1, y1, 0]]
    pos = np.array(p, np.float32)
    idx = np.array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7], np.uint16)
    blob = pos.tobytes() + idx.tobytes()
    js = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
          'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}],
          'buffers': [{'byteLength': len(blob)}],
          'bufferViews': [{'buffer': 0, 'byteLength': pos.nbytes}, {'buffer': 0, 'byteOffset': pos.nbytes, 'byteLength': idx.nbytes}],
          'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 8, 'type': 'VEC3', 'min': [-0.1, 0, 0], 'max': [0.1, 1.8, 0]},
                        {'bufferView': 1, 'componentType': 5123, 'count': 12, 'type': 'SCALAR'}]}
    return js, blob


def scrivi_glb(percorso):
    js, blob = modello()
    j = json.dumps(js).encode()
    j += b' ' * (-len(j) % 4)
    blob += b'\0' * (-len(blob) % 4)
    with open(percorso, 'wb') as f:
        f.write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(j) + 8 + len(blob)))
        f.write(struct.pack('<I', len(j)) + b'JSON' + j + struct.pack('<I', len(blob)) + b'BIN\0' + blob)


def scrivi_gltf(percorso):
    js, blob = modello()
    js['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(blob).decode()
    with open(percorso, 'w') as f:
        json.dump(js, f)


class MotoreFinto:
    """Trova un elmo e uno stivale grandi come tutta la foto (il riconoscitore poi li ammette solo nelle loro zone)."""
    dispositivo = 'finto'

    def __init__(self, elmo=0.3):
        self.elmo = elmo

    def carica(self, *_a):
        pass

    def libera(self):
        pass

    def libera_se_fermo(self, _m):
        pass

    def trova(self, im, parole, soglia):
        return [(parole.index(p), s, [0, 0, im.width, im.height]) for p, s in (('a helmet', self.elmo), ('a boot', 0.1)) if p in parole]

    def ritaglia(self, im, riquadri):
        return [np.ones((im.height, im.width), bool) for _ in riquadri]


class Prove(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ['NG_RICONOSCITORE_RADICE'] = self.tmp

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def lavoro(self, modello, nfacce=4):
        lav = os.path.join(self.tmp, 'riconoscitore', '_scansione', 'bd-1-123')
        os.makedirs(lav)
        json.dump({'tipo': 'scansione', 'formato': 'scansione/1', 'chiave': 'bd-1', 'modello': modello, 'nfacce': nfacce},
                  open(os.path.join(lav, 'info.json'), 'w'))
        return lav

    def test_legge_glb_e_gltf_uguali(self):
        a, b = os.path.join(self.tmp, 'm.glb'), os.path.join(self.tmp, 'm.gltf')
        scrivi_glb(a)
        scrivi_gltf(b)
        ma, mb = gltf.carica(a), gltf.carica(b)
        self.assertEqual(len(ma.t), 4)
        np.testing.assert_allclose(ma.v, mb.v)
        # Z in alto, base a 0, faccia verso −Y: la testa sta in cima
        self.assertAlmostEqual(float(ma.v[:, 2].max()), 1.8, 5)
        self.assertAlmostEqual(float(np.abs(ma.v[:, 1]).max()), 0.0, 5)

    def test_formato_non_letto(self):
        with self.assertRaisesRegex(ValueError, 'non letto'):
            gltf.carica(os.path.join(self.tmp, 'm.fbx'))

    @unittest.skipUnless(GPU, 'moderngl senza contesto OpenGL')
    def test_scansione(self):
        g = os.path.join(self.tmp, 'm.glb')
        scrivi_glb(g)
        lav = self.lavoro(g)
        ric = Riconoscitore(motore=MotoreFinto())
        self.assertIn(lav, trova_lavori(self.tmp))
        self.assertFalse(ric.gia_fatto(lav))
        ric.fai(lav)
        self.assertTrue(ric.gia_fatto(lav))
        f = json.load(open(os.path.join(lav, 'fatto.json')))
        self.assertEqual((f['formato'], f['chiave'], f['facce']), ('scansione/1', 'bd-1', 4))
        p = json.load(open(os.path.join(lav, 'bd-1.pezzi_proposta.json')))
        self.assertEqual(p['lati'], 'modello')   # il Banco non dipende dal numero di versione (24/12)
        self.assertEqual(p['formato'], 'pezzi-proposta/1')
        lab = np.frombuffer(base64.b64decode(p['lab']), np.uint8)
        zona = np.frombuffer(base64.b64decode(p['zona']), np.uint8)
        sic = np.frombuffer(base64.b64decode(p['sicurezza']), np.uint8)
        self.assertEqual([p['tipi'][i] for i in lab], ['elmo', 'elmo', 'stivale', 'stivale'])
        self.assertEqual([p['zone'][i] for i in zona], ['testa', 'testa', 'gambe', 'gambe'])
        self.assertTrue((sic > 0).all() and (sic <= 100).all())
        self.assertEqual(p['firma']['facce'], 4)

    def test_scheletro_dal_banco_e_parti(self):
        from riconoscitore.scansione import scheletro
        g = os.path.join(self.tmp, 'm.glb')
        scrivi_glb(g)
        m = gltf.carica(g)
        # spazio banco: scena glTF (Y in alto) × scala del Banco (1 per un modello alto 1,8)
        sch = {'spazio': 'banco', 'punti': {'spalla_S': [0.2, 1.45, 0], 'spalla_D': [-0.2, 1.45, 0], 'anca_S': [0.1, 0.95, 0],
                                           'anca_D': [-0.1, 0.95, 0], 'naso': [0, 1.7, 0.05]}}
        pt = scheletro.punti_qui(sch, m)
        np.testing.assert_allclose(pt['naso'], [0, -0.05, 1.7])
        self.assertTrue(scheletro.basta(pt))
        C = np.array([[0, 0, 1.75], [0, 0, 1.2], [0.0, 0, 0.3]])
        parte, _lato, T, _D, _c, _l = scheletro.parti(C, pt)
        self.assertEqual([scheletro.PARTI[p] for p in parte], ['testa', 'busto', 'gamba'])
        # lo spallaccio non può stare sulla pancia (busto a metà), lo stivale sì in fondo alla gamba
        from riconoscitore.scansione import leggi_regole
        _s, PEZZI = leggi_regole()
        A = scheletro.ammessi(PEZZI, parte, T)
        tipi = [p['tipo'] for p in PEZZI]
        self.assertFalse(A[1, tipi.index('spallaccio')])
        self.assertTrue(A[2, tipi.index('stivale')])
        self.assertTrue(A[1, tipi.index('mantello')])
        # lato del MODELLO dal nome del punto (24/12: sx e dx erano scambiate): il braccio dal lato di spalla_S è «sx»
        pt2 = dict(pt, gomito_S=pt['spalla_S'] + [0.1, 0, -0.3], gomito_D=pt['spalla_D'] + [-0.1, 0, -0.3])
        C2 = np.array([pt['spalla_S'] + [0.08, 0, -0.15], pt['spalla_D'] + [-0.08, 0, -0.15]])
        parte2, lato2, T2, _D, _c, _l = scheletro.parti(C2, pt2)
        nomi = ['testa', 'busto', 'braccio_sx', 'braccio_dx', 'mano_sx', 'mano_dx', 'gambe']
        z = scheletro.zone_da_parti(parte2, lato2, T2, nomi)
        self.assertEqual([nomi[i] for i in z], ['braccio_sx', 'braccio_dx'])

    @unittest.skipUnless(GPU, 'moderngl senza contesto OpenGL')
    def test_scansione_con_scheletro(self):
        g = os.path.join(self.tmp, 'm.glb')
        scrivi_glb(g)
        lav = self.lavoro(g)
        with open(os.path.join(lav, 'info.json')) as f:
            info = json.load(f)
        info['scheletro'] = {'spazio': 'banco', 'punti': {'spalla_S': [0.2, 1.45, 0], 'spalla_D': [-0.2, 1.45, 0],
                                                          'anca_S': [0.1, 0.95, 0], 'anca_D': [-0.1, 0.95, 0], 'naso': [0, 1.7, 0.05]}}
        with open(os.path.join(lav, 'info.json'), 'w') as f:
            json.dump(info, f)
        Riconoscitore(motore=MotoreFinto()).fai(lav)
        with open(os.path.join(lav, 'fatto.json')) as f:
            fatto = json.load(f)
        self.assertTrue(fatto['metodo']['scheletro'])
        with open(os.path.join(lav, 'bd-1.pezzi_proposta.json')) as f:
            p = json.load(f)
        lab = np.frombuffer(base64.b64decode(p['lab']), np.uint8)
        self.assertEqual([p['tipi'][i] for i in lab][:2], ['elmo', 'elmo'])

    @unittest.skipUnless(GPU, 'moderngl senza contesto OpenGL')
    def test_triangoli_diversi_dal_banco_errore_in_fatto(self):
        g = os.path.join(self.tmp, 'm.glb')
        scrivi_glb(g)
        lav = self.lavoro(g, nfacce=5)
        with self.assertRaises(ValueError):
            Riconoscitore(motore=MotoreFinto()).fai(lav)
        self.assertIn('ordine diverso', json.load(open(os.path.join(lav, 'fatto.json')))['errore'])

    def lavoro_gruppo(self, sel):
        g = os.path.join(self.tmp, 'm.glb')
        scrivi_glb(g)
        lav = os.path.join(self.tmp, 'riconoscitore', '_gruppo', 'bd-1-9')
        os.makedirs(lav)
        np.array(sel, np.uint8).tofile(os.path.join(lav, 'gruppo.bin'))
        with open(os.path.join(lav, 'info.json'), 'w') as f:
            json.dump({'tipo': 'gruppo', 'formato': 'gruppo/1', 'chiave': 'bd-1', 'modello': g, 'nfacce': 4, 'nome': 'testa'}, f)
        return lav

    @unittest.skipUnless(GPU, 'moderngl senza contesto OpenGL')
    def test_gruppo(self):
        lav = self.lavoro_gruppo([1, 1, 0, 0])
        ric = Riconoscitore(motore=MotoreFinto())
        self.assertIn(lav, trova_lavori(self.tmp))
        ric.fai(lav)
        self.assertTrue(ric.gia_fatto(lav))
        with open(os.path.join(lav, 'bd-1.gruppo.json')) as f:
            p = json.load(f)
        self.assertEqual(p['formato'], 'gruppo-proposta/1')
        self.assertEqual((p['nome'], p['facce_gruppo']), ('testa', 2))
        # elmo (0,3) batte stivale (0,1) in ogni foto che vede il gruppo
        self.assertEqual(p['tipi'][0]['tipo'], 'elmo')
        self.assertEqual(p['tipi'][0]['sicurezza'], 1.0)
        self.assertFalse(p['non_so'])
        self.assertEqual(len(p['colori']), 1)
        self.assertAlmostEqual(p['colori'][0]['quota'], 1.0)

    @unittest.skipUnless(GPU, 'moderngl senza contesto OpenGL')
    def test_gruppo_punteggio_basso_non_so(self):
        lav = self.lavoro_gruppo([1, 1, 0, 0])
        Riconoscitore(motore=MotoreFinto(elmo=0.114)).fai(lav)
        with open(os.path.join(lav, 'bd-1.gruppo.json')) as f:
            p = json.load(f)
        self.assertEqual((p['tipi'][0]['tipo'], p['tipi'][0]['sicurezza']), ('elmo', 1.0))
        self.assertTrue(p['non_so'])

    def test_gruppo_lunghezza_sbagliata(self):
        lav = self.lavoro_gruppo([1, 1, 0])
        with self.assertRaises(ValueError):
            Riconoscitore(motore=MotoreFinto()).fai(lav)
        with open(os.path.join(lav, 'fatto.json')) as f:
            self.assertIn('gruppo.bin', json.load(f)['errore'])

    def test_a_parte_legge_fatto_del_figlio(self):
        import subprocess
        from unittest import mock
        from riconoscitore import servizio
        lav = self.lavoro(os.path.join(self.tmp, 'm.glb'))
        ric = Riconoscitore(motore=MotoreFinto())

        def figlio(cmd, **kw):
            self.assertEqual(cmd[-2:], ['lavoro', lav])
            self.assertEqual(kw['env']['NG_RICONOSCITORE_FIGLIO'], '1')
            with open(os.path.join(lav, 'fatto.json'), 'w') as f:
                json.dump({'formato': 'scansione/1', 'secondi': 1, 'conta': {'elmo': 2}}, f)
            return subprocess.CompletedProcess(cmd, 0)
        with mock.patch.object(servizio, 'Motore', MotoreFinto), mock.patch.object(servizio.subprocess, 'run', figlio):
            self.assertTrue(ric.da_fare_a_parte('scansione'))
            self.assertEqual(ric.fai(lav)['conta'], {'elmo': 2})

        def figlio_muto(cmd, **kw):
            return subprocess.CompletedProcess(cmd, 3)
        with mock.patch.object(servizio, 'Motore', MotoreFinto), mock.patch.object(servizio.subprocess, 'run', figlio_muto):
            with self.assertRaises(RuntimeError):
                ric.fai(lav)
        with open(os.path.join(lav, 'fatto.json')) as f:
            self.assertIn('codice 3', json.load(f)['errore'])

    def test_fbx_errore_in_fatto(self):
        lav = self.lavoro(os.path.join(self.tmp, 'manca.fbx'))
        with self.assertRaises(ValueError):
            Riconoscitore(motore=MotoreFinto()).fai(lav)
        self.assertIn('errore', json.load(open(os.path.join(lav, 'fatto.json'))))


if __name__ == '__main__':
    unittest.main()


class ZoneFuoriDaiRiquadri(unittest.TestCase):
    def test_ogni_faccia_ha_una_zona(self):
        """Il Banco scarta una proposta con zona 255: chi sta fuori da tutti i riquadri va nel più vicino."""
        from riconoscitore import scansione as S
        seg, _ = S.leggi_regole()

        class F:
            H, cx0 = 2.0, 0.0
            C = np.array([[0, 0, 1.0], [2.2, 0, 1.4], [-2.2, 0, 1.4], [0, 0, 3.0], [0.9, 0, 0.05]])
        z = S.zona_di(F, seg['zone'], seg.get('ordine_proposta', [x['nome'] for x in seg['zone']]))
        nomi = [x['nome'] for x in seg['zone']]
        self.assertTrue((z < len(nomi)).all())
        self.assertEqual(nomi[z[1]], 'braccio_sx')
        self.assertEqual(nomi[z[2]], 'braccio_dx')
        self.assertEqual(nomi[z[3]], 'testa')


class RegioniGrandi(unittest.TestCase):
    def test_regione_grande_si_ridivide(self):
        """Una regione oltre «grande» si ridivide a soglie più strette (Ivorae: abito, pelle e velo in una regione)."""
        from riconoscitore.scansione import regioni as R
        n = 20
        xs, ys = np.meshgrid(np.arange(n + 1, dtype=float), np.arange(2, dtype=float))
        V = np.c_[xs.ravel(), ys.ravel(), np.zeros(xs.size)]
        T = []
        for i in range(n):
            a, b, c, d = i, i + 1, n + 1 + i, n + 2 + i
            T += [[a, b, c], [b, d, c]]
        T = np.array(T)
        A, B, lung = R.lati_e_lunghezze(V, T, V)
        col = np.zeros((len(T), 3))
        col[len(T) // 2:, 0] = 8.0                 # salto di colore debole a metà
        reg, _ = R.regioni(V, T, A, B, lung, col)
        self.assertEqual(len(np.unique(reg)), 1)
        reg, _ = R.regioni(V, T, A, B, lung, col, grande=0.3, livelli=[[0.2, 6]])
        self.assertEqual(len(np.unique(reg)), 2)
