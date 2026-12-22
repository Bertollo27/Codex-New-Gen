"""Giro della scansione a pezzi su un elenco di modelli («taglio intelligente», Nico 22/12): un modello alla volta, in un
processo figlio, su copie fuori dai fascicoli del Banco.

  python prove/giro_modelli.py <elenco.txt> <Modelli studio> <uscita> [--fascicoli D:\\Banco di Dissezione\\fascicoli]
                               [--prima <cartella delle proposte vecchie>] [--memoria 80] [--solo chiave,chiave]

elenco.txt: righe «chiave|percorso del .glb» (come studio-pezzi/script/elenco.txt); del percorso conta solo la parte dopo
«Modelli studio/», che si attacca alla cartella data; un percorso assoluto senza «Modelli studio» resta com'è. Con --fascicoli, se un fascicolo del Banco ha già chiesto una
scansione dello stesso .glb con lo scheletro, si usa quello scheletro. Prima di ogni modello si guarda la memoria del
PC: sopra --memoria (percento) si aspetta fino a 5 minuti, poi il giro si ferma e lo scrive.

In <uscita>\\<chiave>\\: info.json, <chiave>.pezzi_proposta.json, fatto.json, dopo.png e, con --prima, prima.png. Le
proposte nuove sono copiate anche in <uscita>\\proposte\\ (per la tavola del Banco). In <uscita>\\giro.json una riga per
modello: chiave, secondi, scheletro sì/no, quota di «da classificare» e di non visti sulle facce, quota dei tipi veri,
zone mancanti (facce senza zona: devono essere 0), errore.
"""
import argparse
import base64
import ctypes
import glob
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)


def memoria_usata():
    """Percento della RAM in uso (Windows o Linux)."""
    if os.name == 'nt':
        class M(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + \
                       [(n, ctypes.c_ulonglong) for n in ('a', 'b', 'c', 'd', 'e', 'f', 'g')]
        m = M()
        m.dwLength = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return float(m.dwMemoryLoad)
    v = {}
    with open('/proc/meminfo') as f:
        for r in f:
            k, x = r.split(':')
            v[k] = int(x.split()[0])
    return 100.0 * (1 - v['MemAvailable'] / v['MemTotal'])


def leggi_elenco(percorso, modelli):
    righe = []
    with open(percorso, encoding='utf-8') as f:
        for r in f:
            r = r.strip()
            if not r or r.startswith('#'):
                continue
            chiave, p = r.split('|', 1)
            q = p.replace('\\', '/')
            if 'Modelli studio/' in q:
                dopo = q.split('Modelli studio/', 1)[1]
                righe.append((chiave, os.path.join(modelli, *dopo.split('/'))))
            elif os.path.isabs(p) or p[1:3] in (':\\', ':/'):
                righe.append((chiave, p))          # percorso assoluto (anche D:\… su Windows): così com'è
            else:
                righe.append((chiave, os.path.join(modelli, *q.split('/'))))
    return righe


def scheletri_dai_fascicoli(cartella):
    """Nome del .glb (minuscolo) → ultimo blocco «scheletro» chiesto dal Banco per quel modello."""
    trovati = {}
    for info in sorted(glob.glob(os.path.join(cartella, '*', 'riconoscitore', '_scansione', '*', 'info.json')),
                       key=os.path.getmtime):
        try:
            with open(info, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if d.get('scheletro') and d.get('modello'):
            trovati[os.path.basename(d['modello']).lower()] = d['scheletro']
    return trovati


def conte(proposta):
    with open(proposta, encoding='utf-8') as f:
        p = json.load(f)
    p = p.get('dati', p)
    lab = np.frombuffer(base64.b64decode(p['lab']), np.uint8)
    zona = np.frombuffer(base64.b64decode(p['zona']), np.uint8)
    K = len(p['tipi'])
    n = max(len(lab), 1)
    dc = p['tipi'].index('da_classificare') if 'da_classificare' in p['tipi'] else -1
    return {'facce': int(len(lab)), 'da_classificare': round(float((lab == dc).sum()) / n, 4),
            'non_visto': round(float((lab == 255).sum()) / n, 4),
            'tipi_veri': round(float(((lab < K) & (lab != dc)).sum()) / n, 4),
            'zone_mancanti': int((zona >= len(p['zone'])).sum())}


def disegna(modello, proposta, uscita):
    subprocess.run([sys.executable, os.path.join(QUI, 'vedi_proposta.py'), modello, proposta, uscita, '500'],
                   check=False, capture_output=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('elenco')
    a.add_argument('modelli')
    a.add_argument('uscita')
    a.add_argument('--fascicoli')
    a.add_argument('--prima')
    a.add_argument('--memoria', type=float, default=80)
    a.add_argument('--solo')
    o = a.parse_args()
    righe = leggi_elenco(o.elenco, o.modelli)
    if o.solo:
        scelti = set(o.solo.split(','))
        righe = [r for r in righe if r[0] in scelti]
    sch = scheletri_dai_fascicoli(o.fascicoli) if o.fascicoli else {}
    os.makedirs(os.path.join(o.uscita, 'proposte'), exist_ok=True)
    giro = []
    for chiave, modello in righe:
        attesa = 0
        while memoria_usata() > o.memoria and attesa < 300:
            time.sleep(10)
            attesa += 10
        if memoria_usata() > o.memoria:
            giro.append({'chiave': chiave, 'errore': f'memoria oltre {o.memoria:.0f}%: giro fermato'})
            print(giro[-1], flush=True)
            break
        c = os.path.join(o.uscita, chiave)
        if os.path.isdir(c):
            shutil.rmtree(c)
        os.makedirs(c)
        info = {'tipo': 'scansione', 'formato': 'scansione/1', 'chiave': chiave, 'modello': modello}
        s = sch.get(os.path.basename(modello).lower())
        if s:
            info['scheletro'] = s
        with open(os.path.join(c, 'info.json'), 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
        riga = {'chiave': chiave, 'modello': modello, 'scheletro': bool(s)}
        t0 = time.time()
        env = dict(os.environ, NG_RICONOSCITORE_FIGLIO='1')
        r = subprocess.run([sys.executable, '-m', 'riconoscitore', 'lavoro', c], cwd=RADICE, env=env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        riga['secondi'] = round(time.time() - t0, 1)
        try:
            with open(os.path.join(c, 'fatto.json'), encoding='utf-8') as f:
                fatto = json.load(f)
        except (OSError, ValueError):
            fatto = {'errore': (r.stderr or r.stdout or 'nessun fatto.json')[-500:]}
        if fatto.get('errore'):
            riga['errore'] = fatto['errore']
        else:
            prop = os.path.join(c, fatto['proposta'])
            riga.update(conte(prop))
            riga['metodo'] = fatto.get('metodo')
            shutil.copy(prop, os.path.join(o.uscita, 'proposte'))
            disegna(modello, prop, os.path.join(c, 'dopo.png'))
            vecchia = os.path.join(o.prima, f'{chiave}.pezzi_proposta.json') if o.prima else None
            if vecchia and os.path.exists(vecchia):
                riga['prima'] = conte(vecchia)
                disegna(modello, vecchia, os.path.join(c, 'prima.png'))
        giro.append(riga)
        print(json.dumps(riga, ensure_ascii=False), flush=True)
        with open(os.path.join(o.uscita, 'giro.json'), 'w', encoding='utf-8') as f:
            json.dump(giro, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
