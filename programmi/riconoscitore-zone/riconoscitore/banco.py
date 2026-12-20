"""Scrive le zone nel «<chiave>.banco.json» accanto al modello, senza toccare le altre analisi del Banco."""
import base64
import json
import os
import time

FORMATO_ZONE = 'zone/1'


def leggi(percorso):
    try:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def zone_salvate(percorso):
    d = leggi(percorso)
    return (d or {}).get('zone')


def scrivi_zone(percorso, chiave, modello, zone):
    """Unisce la voce «zone» al file (lo crea se manca) e lo sostituisce in un colpo solo: il Banco non legge mai mezzo file."""
    d = leggi(percorso)
    if d is None:
        d = {'formato': 'banco-analisi/1', 'modello': modello, 'chiave': chiave, 'quando': time.strftime('%Y-%m-%dT%H:%M:%S')}
    elif d.get('chiave') and d['chiave'] != chiave:
        raise ValueError(f'{percorso} è del modello «{d["chiave"]}», non di «{chiave}»')
    d['zone'] = zone
    tmp = percorso + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, percorso)


def componi(risultato, fam_doc, voci, programma, impostazioni, impronta, dispositivo):
    """La voce «zone» del .banco.json. lab[i] = zona del triangolo i della base: 0 non visto, 1 non so, 2+ famiglia."""
    return {
        'formato': FORMATO_ZONE,
        'quando': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'programma': programma,
        'impronta': impronta,
        'dispositivo': dispositivo,
        'soglie': {'soglia': impostazioni['soglia'], 'soglia_piccole': impostazioni['soglia_piccole']},
        'legenda': {'0': 'non visto', '1': 'non so', **{str(2 + i): f['codice'] for i, f in enumerate(fam_doc['famiglie'])}},
        'famiglie': {'versione': fam_doc['versione'],
                     'voci': [{'codice': v['codice'], 'nome': v['nome'], 'famiglia': fam_doc['famiglie'][v['famiglia']]['codice']} for v in voci]},
        'facce': int(risultato['lab'].size),
        'lab': base64.b64encode(risultato['lab'].astype('uint8').tobytes()).decode(),
        # voce più votata per triangolo: 0 nessuna, k = voci[k-1]; uint16 little endian
        'voce': base64.b64encode(risultato['voce'].astype('<u2').tobytes()).decode(),
        'conta': risultato['conta'],
        'viste': risultato['viste'],
        'secondi': risultato['secondi'],
    }
