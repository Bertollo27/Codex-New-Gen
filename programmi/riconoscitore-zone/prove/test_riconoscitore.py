"""Prove senza modelli veri (un motore finto al posto di OWLv2 e SAM): voto, «non so», soglie, .banco.json, serie.
Si lanciano con:  python -m unittest discover -s programmi/riconoscitore-zone/prove
"""
import base64
import json
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from riconoscitore import banco, lavoro  # noqa: E402
from riconoscitore.servizio import Riconoscitore, trova_lavori  # noqa: E402

FAM = os.path.join(os.path.dirname(__file__), '..', 'riconoscitore', 'famiglie.json')
L = 64


class MotoreFinto:
    """Trova «mano» (punteggio 0,10: solo sopra la soglia delle parti piccole) nella metà sinistra e «abito» in alto a destra."""
    dispositivo = 'finto'

    def __init__(self):
        self.chiamate = 0

    def carica(self, *_a):
        pass

    def libera(self):
        pass

    def libera_se_fermo(self, _m):
        pass

    def trova(self, im, parole, soglia):
        self.chiamate += 1
        w = im.width
        out = []
        if 'a bare hand' in parole:
            out.append((parole.index('a bare hand'), 0.10, [0, 0, w / 2, w]))
        if 'a dress' in parole:
            out.append((parole.index('a dress'), 0.30, [w * 0.55, 0, w, w / 2]))
        return [o for o in out if o[1] >= soglia]

    def ritaglia_punti(self, im, punti):
        # tre proposte per punto: tutta la metà sinistra (iou 0,9), tutta l'immagine (0,9), un pixel (0,5)
        k = len(punti)
        M = np.zeros((k, 3, im.height, im.width), bool)
        M[:, 0, :, : im.width // 2] = True
        M[:, 1] = True
        M[:, 2, 0, 0] = True
        return M, np.tile([0.9, 0.9, 0.5], (k, 1))

    def ritaglia(self, im, riquadri):
        out = []
        for x0, y0, x1, y1 in riquadri:
            m = np.zeros((im.height, im.width), bool)
            m[int(y0):int(y1), int(x0):int(x1)] = True
            out.append(m)
        return out


def prepara(base, chiave='prova', angoli=('0', '90')):
    """Un modello di 4 triangoli che riempiono la foto a quadranti: 1 alto-sx, 2 alto-dx, 3 basso-sx, 4 basso-dx."""
    cart = os.path.join(base, '_zone', chiave)
    os.makedirs(cart)
    ID = np.zeros((L, L), np.uint32)
    h = L // 2
    ID[:h, :h], ID[:h, h:], ID[h:, :h], ID[h:, h:] = 1, 2, 3, 4
    for a in angoli:
        Image.new('RGB', (L, L), (150, 150, 150)).save(os.path.join(cart, f'col_{a}.png'))
        ID.tofile(os.path.join(cart, f'id_{a}.bin'))
    with open(os.path.join(cart, 'info.json'), 'w') as f:
        json.dump({'LATO': L, 'angoli': list(angoli), 'nfacce': 5, 'modello': 'Prova.glb'}, f)
    return cart


class Prove(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.r = os.path.join(self.tmp, 'installato')
        os.makedirs(self.r)
        os.environ['NG_RICONOSCITORE_RADICE'] = self.r

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_famiglie_codici_fissi_unici(self):
        d, voci = lavoro.leggi_famiglie(FAM)
        self.assertTrue(all(v['codice'].startswith('ZON-') for v in voci))
        self.assertEqual(len({v['codice'] for v in voci}), len(voci))

    def test_chiave_come_il_banco(self):
        self.assertEqual(lavoro.chiave_di('IVORAE — The Faceless Queen.glb'), 'ivorae_the_faceless_queen')

    def test_voto_non_so_e_soglia_piccole(self):
        cart = prepara(self.tmp)
        ric = Riconoscitore(motore=MotoreFinto())
        esito = ric.fai(cart)
        d = json.load(open(os.path.join(self.tmp, 'prova.banco.json')))
        z = d['zone']
        lab = np.frombuffer(base64.b64decode(z['lab']), np.uint8)
        # 5 facce: 1 e 3 a sinistra = mano (pelle), 2 = abito (vestito), 4 coperta da nessuno = non so, 5 mai vista
        self.assertEqual(lab.tolist(), [2, 3, 2, 1, 0])
        self.assertEqual(z['legenda']['2'], 'pelle')
        voce = np.frombuffer(base64.b64decode(z['voce']), '<u2')
        nomi = [v['codice'] for v in z['famiglie']['voci']]
        self.assertEqual(nomi[voce[0] - 1], 'ZON-0002')
        self.assertEqual(esito['conta'], {'non_viste': 1, 'non_so': 1, 'cambiate_maggioranza': None, 'isole_tolte': None, 'pelle': 2, 'vestito': 1})
        self.assertTrue(os.path.exists(os.path.join(cart, 'vot_0.png')))

    def test_soglia_alta_per_le_piccole_toglie_la_mano(self):
        cart = prepara(self.tmp)
        with open(os.path.join(self.r, 'impostazioni.json'), 'w') as f:
            json.dump({'soglia_piccole': 0.2}, f)
        ric = Riconoscitore(motore=MotoreFinto())
        ric.fai(cart)
        z = banco.zone_salvate(os.path.join(self.tmp, 'prova.banco.json'))
        self.assertEqual(np.frombuffer(base64.b64decode(z['lab']), np.uint8).tolist(), [1, 3, 1, 1, 0])

    def test_quota_della_pelle(self):
        fam, _v = lavoro.leggi_famiglie(FAM)
        voti = np.array([[0, 1, 0], [0, 2, 3]], float)  # faccia 1: pelle 1 vestito 2 (33% < 35%) → vestito
        voti[0, 1] = 1.1  # 1,1 / 3,1 = 35,5% → pelle
        lab = lavoro.decidi(voti, np.array([0, 3, 3]), fam['famiglie'])
        self.assertEqual(lab.tolist(), [2, 3])

    def test_isole_piccole_staccate_diventano_non_so(self):
        fam, _v = lavoro.leggi_famiglie(FAM)
        # striscia di 400 triangoli uniti per lati (isola grande) + 1 triangolo staccato (0,25% < 0,5%) + vestito
        N = 402
        facce = np.array([[i, i + 1, i + 2] for i in range(400)] + [[1000, 1001, 1002], [2000, 2001, 2002]], np.uint32)
        lab = np.array([2] * 401 + [3], np.uint8)
        tolte = lavoro.rifinisci(lab, facce, fam['famiglie'])[1]
        self.assertEqual(tolte, 1)
        self.assertEqual(lab[400], 1)
        self.assertTrue((lab[:400] == 2).all() and lab[401] == 3)
        self.assertEqual(N, lab.size)

    def test_i_non_visti_non_spezzano_le_isole(self):
        fam, _v = lavoro.leggi_famiglie(FAM)
        # striscia di 400: pelle con un buco di triangoli non visti ogni 10 → resta un'isola sola, niente tolto
        facce = np.array([[i, i + 1, i + 2] for i in range(400)] + [[1000, 1001, 1002]], np.uint32)
        lab = np.array([0 if i % 10 == 5 else 2 for i in range(400)] + [3], np.uint8)
        self.assertEqual(lavoro.rifinisci(lab, facce, fam['famiglie'])[1], 0)
        self.assertEqual(int((lab == 0).sum()), 40)

    def test_maggioranza_dei_vicini(self):
        # ventaglio: triangolo 0 al centro con 3 vicini (1, 2, 3) tutti vestito → 0 da pelle passa a vestito
        V = np.array([[1, 2, 3], [0, -1, -1], [0, -1, -1], [0, -1, -1]])
        lab = np.array([2, 3, 3, 3], np.uint8)
        self.assertEqual(lavoro.maggioranza(lab, V).tolist(), [3, 3, 3, 3])
        # due vicini in disaccordo: nessun cambio; vicini «non visti» non si copiano mai
        self.assertEqual(lavoro.maggioranza(np.array([2, 3, 1, 0], np.uint8), V).tolist(), [2, 3, 1, 0])
        self.assertEqual(lavoro.maggioranza(np.array([2, 0, 0, 3], np.uint8), V).tolist(), [2, 0, 0, 3])

    def test_vicini_da_lati(self):
        facce = np.array([[0, 1, 2], [1, 2, 3], [2, 3, 4]], np.uint32)
        a, b = lavoro.lati_comuni(facce)
        V = lavoro.vicini3(a, b, 3)
        self.assertEqual(sorted(V[1][V[1] >= 0].tolist()), [0, 2])

    def test_completa(self):
        prepara(self.tmp, 'mod')  # foto in _zone/mod: facce 1 alto-sx, 2 alto-dx, 3 basso-sx, 4 basso-dx, 5 mai vista
        lav = os.path.join(self.tmp, '_completa', 'mod-123')
        os.makedirs(lav)
        np.array([1, 0, 0, 0, 0], np.uint8).tofile(os.path.join(lav, 'campione.bin'))  # campione = faccia 1
        json.dump({'tipo': 'completa', 'formato': 'completa/1', 'chiave': 'mod', 'nfacce': 5, 'campione': 1,
                   'foto': '_zone/mod'}, open(os.path.join(lav, 'info.json'), 'w'))
        ric = Riconoscitore(motore=MotoreFinto())
        self.assertIn(lav, trova_lavori(self.tmp))
        self.assertFalse(ric.gia_fatto(lav))
        ric.fai(lav)
        cop = np.fromfile(os.path.join(lav, 'copertura.bin'), np.uint8).tolist()
        # vince la metà sinistra (campione dentro, meno «altro» dell'immagine intera): facce 1 e 3 al 100%
        self.assertEqual(cop, [100, 0, 100, 0, 255])
        self.assertTrue(ric.gia_fatto(lav))
        f = json.load(open(os.path.join(lav, 'fatto.json')))
        self.assertEqual((f['formato'], f['coperte_60'], f['coperte_60_campione'], f['nuove_60']), ('completa/1', 2, 1, 1))

    def test_completa_errore_scrive_fatto(self):
        lav = os.path.join(self.tmp, '_completa', 'x-1')
        os.makedirs(lav)
        json.dump({'tipo': 'completa', 'nfacce': 5, 'foto': '_zone/manca'}, open(os.path.join(lav, 'info.json'), 'w'))
        np.zeros(5, np.uint8).tofile(os.path.join(lav, 'campione.bin'))
        with self.assertRaises(Exception):
            Riconoscitore(motore=MotoreFinto()).fai(lav)
        self.assertIn('errore', json.load(open(os.path.join(lav, 'fatto.json'))))

    def test_spalla_nuda_ritirata(self):
        d, voci = lavoro.leggi_famiglie(FAM)
        self.assertNotIn('ZON-0004', [v['codice'] for v in voci])
        self.assertIn('ZON-0004', d['ritirati'])

    def test_unisce_senza_toccare_le_altre_analisi(self):
        cart = prepara(self.tmp, 'ivorae')
        p = os.path.join(self.tmp, 'ivorae.banco.json')
        json.dump({'formato': 'banco-analisi/1', 'chiave': 'ivorae', 'pattern': {'k': 8}}, open(p, 'w'))
        Riconoscitore(motore=MotoreFinto()).fai(cart)
        d = json.load(open(p))
        self.assertEqual(d['pattern'], {'k': 8})
        self.assertEqual(d['zone']['formato'], 'zone/1')

    def test_rifiuta_banco_di_un_altro_modello(self):
        cart = prepara(self.tmp, 'ivorae')
        json.dump({'chiave': 'harley'}, open(os.path.join(self.tmp, 'ivorae.banco.json'), 'w'))
        with self.assertRaises(ValueError):
            Riconoscitore(motore=MotoreFinto()).fai(cart)

    def test_viste_mirate_con_peso_e_parole(self):
        cart = prepara(self.tmp, angoli=('0', 'mano_S'))
        info = json.load(open(os.path.join(cart, 'info.json')))
        info['viste'] = [{'nome': '0'}, {'nome': 'mano_S', 'peso': 3, 'cerca': ['ZON-0101']}]
        json.dump(info, open(os.path.join(cart, 'info.json'), 'w'))
        lav = lavoro.leggi_lavoro(cart)
        self.assertEqual(lav['viste'][1]['peso'], 3.0)
        z = Riconoscitore(motore=MotoreFinto()).fai(cart)
        self.assertEqual(z['conta']['vestito'], 1)

    def test_serie_salta_il_fatto_e_rifa_il_cambiato(self):
        prepara(self.tmp, 'a')
        prepara(self.tmp, 'b')
        self.assertEqual(len(trova_lavori(self.tmp)), 2)
        m = MotoreFinto()
        ric = Riconoscitore(motore=m)
        self.assertEqual(len(ric.serie(self.tmp)), 2)
        while not ric.coda.empty():
            _p, _n, c, _f = ric.coda.get()
            ric.fai(c)
            ric.in_coda.discard(c)
        self.assertEqual(ric.serie(self.tmp), [])
        info = os.path.join(self.tmp, '_zone', 'a', 'info.json')
        os.utime(info, (os.path.getmtime(info) + 10,) * 2)
        self.assertEqual(len(ric.serie(self.tmp)), 1)

    def test_nuova_versione_non_rifa_le_zone(self):
        import riconoscitore
        prepara(self.tmp, 'a')
        ric = Riconoscitore(motore=MotoreFinto())
        ric.fai(os.path.join(self.tmp, '_zone', 'a'))
        vecchia = riconoscitore.servizio.VERSIONE
        try:
            riconoscitore.servizio.VERSIONE = '9.9.9'
            self.assertEqual(ric.serie(self.tmp), [])
        finally:
            riconoscitore.servizio.VERSIONE = vecchia


if __name__ == '__main__':
    unittest.main()
