"""Programma residente: tiene i modelli pronti, guarda le cartelle dei modelli e fa i lavori in coda, uno alla volta.

- Guarda le «cartelle» delle impostazioni ogni `controlla_ogni_s` secondi: ogni lavoro nuovo o cambiato
  (`<cartella del modello>/_zone/<chiave>/info.json`) entra in coda da solo.
- Risponde solo da questo PC (127.0.0.1, porta delle impostazioni):
    GET  /stato                      → versione, coda, lavoro in corso, ultimi fatti
    POST /lavoro {"cartella": "…"}   → mette in coda un lavoro (anche se già fatto: lo rifà)
    POST /serie  {"cartella": "…"}   → mette in coda tutti i lavori nuovi o cambiati della cartella
    POST /pausa  {"pausa": true}     → ferma i lavori nuovi e libera la scheda video (false riprende)
- Un file PAUSA nella cartella del programma vale come /pausa.
"""
import json
import logging
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import CODICE, METODO_ZONE, VERSIONE, banco, completa, gruppo, lavoro, scansione
from .motore import Motore, memoria_esaurita

QUI = os.path.dirname(os.path.abspath(__file__))


def radice():
    """Cartella d'installazione: <radice>/programma/riconoscitore/ → <radice>."""
    return os.environ.get('NG_RICONOSCITORE_RADICE') or os.path.dirname(os.path.dirname(QUI))


def impostazioni(r=None):
    r = r or radice()
    with open(os.path.join(QUI, 'impostazioni-base.json'), encoding='utf-8') as f:
        imp = json.load(f)
    imp.pop('spiegazione', None)
    p = os.path.join(r, 'impostazioni.json')
    if os.path.exists(p):
        with open(p, encoding='utf-8-sig') as f:
            imp.update({k: v for k, v in json.load(f).items() if k != 'spiegazione'})
    return imp


def registro(r):
    from logging.handlers import RotatingFileHandler
    os.makedirs(os.path.join(r, 'registro'), exist_ok=True)
    log = logging.getLogger('riconoscitore')
    if not log.handlers:
        log.setLevel(logging.INFO)
        h = RotatingFileHandler(os.path.join(r, 'registro', 'riconoscitore.log'), maxBytes=2_000_000, backupCount=3, encoding='utf-8')
        h.setFormatter(logging.Formatter('%(asctime)s %(message)s', '%Y-%m-%d %H:%M:%S'))
        log.addHandler(h)
        log.addHandler(logging.StreamHandler())
    return log


def tipo_di(cartella):
    """«zone» (foto da riconoscere), «completa» (campione da completare con SAM) o «scansione» (modello da scansionare a
    pezzi): lo dice info.json."""
    try:
        with open(os.path.join(cartella, 'info.json'), encoding='utf-8') as f:
            t = json.load(f).get('tipo')
        return t if t in ('completa', 'scansione', 'gruppo') else 'zone'
    except (OSError, ValueError):
        return 'zone'


def trova_lavori(cartella):
    """Tutte le cartelle di lavoro sotto `cartella` (o lei stessa, se è un lavoro): <…>/_zone/<chiave>/ e
    <…>/_completa/<chiave>-<n>/, <…>/_scansione/<chiave>-<n>/ e <…>/_gruppo/<chiave>-<n>/."""
    if os.path.exists(os.path.join(cartella, 'info.json')):
        return [cartella]
    out = []
    for d, sotto, _file in os.walk(cartella):
        if os.path.basename(d) in ('_zone', '_completa', '_scansione', '_gruppo'):
            out += [os.path.join(d, s) for s in sorted(sotto) if os.path.exists(os.path.join(d, s, 'info.json'))]
            sotto[:] = []
        else:
            sotto[:] = [s for s in sotto if not s.startswith('.')]
    return out


class Riconoscitore:
    def __init__(self, r=None, motore=None):
        self.r = r or radice()
        self.imp = impostazioni(self.r)
        self.log = registro(self.r)
        self.fam_doc, self.voci = lavoro.leggi_famiglie(os.path.join(QUI, 'famiglie.json'))
        self.motore = motore or Motore(os.path.join(self.r, 'modelli'), self.imp['dispositivo'], self.log.info)
        self.coda = queue.PriorityQueue()
        self.contatore = 0
        self.in_coda = set()
        self.in_corso = None
        self.fatti = []
        self.pausa_http = False
        self.ferma = threading.Event()

    # ---- stato
    def in_pausa(self):
        return self.pausa_http or os.path.exists(os.path.join(self.r, 'PAUSA'))

    def stato(self):
        return {'codice': CODICE, 'versione': VERSIONE, 'dispositivo': self.motore.dispositivo, 'pausa': self.in_pausa(),
                'in_corso': self.in_corso, 'coda': sorted(self.in_coda), 'fatti': self.fatti[-20:], 'cartelle': self.imp['cartelle']}

    # ---- coda
    def metti(self, cartella, forza=False):
        cartella = os.path.abspath(cartella)
        if cartella in self.in_coda:
            return False
        if not forza and self.gia_fatto(cartella):
            return False
        self.in_coda.add(cartella)
        # «completa» passa davanti (il Banco aspetta la risposta al massimo 5 minuti), poi «scansione», «gruppo», le zone
        self.contatore += 1
        self.coda.put(({'completa': 0, 'scansione': 1, 'gruppo': 2}.get(tipo_di(cartella), 3), self.contatore, cartella, forza))
        return True

    def serie(self, cartella, forza=False):
        return [c for c in trova_lavori(cartella) if self.metti(c, forza)]

    def gia_fatto(self, cartella):
        if tipo_di(cartella) in ('completa', 'scansione', 'gruppo'):
            return os.path.exists(os.path.join(cartella, 'fatto.json'))
        try:
            lav = lavoro.leggi_lavoro(cartella)
            z = banco.zone_salvate(lav['banco'])
            return bool(z) and z.get('impronta') == lavoro.impronta(lav, self.fam_doc['versione'], METODO_ZONE)
        except Exception:  # noqa: BLE001  un lavoro illeggibile si prova e l'errore finisce nel registro
            return False

    # ---- un lavoro
    def con_risposta(self, cartella, formato, fai):
        """Lavori a cui il Banco aspetta fatto.json: se la memoria video finisce si rifà sul processore, e anche un errore
        finisce in fatto.json, invece di far aspettare il Banco per niente."""
        self.motore.carica()
        try:
            try:
                return fai()
            except Exception as e:  # noqa: BLE001
                if not memoria_esaurita(e) or self.motore.dispositivo == 'cpu':
                    raise
                self.log.info('memoria video finita: rifaccio sul processore')
                self.motore.carica('cpu')
                return fai()
        except Exception as e:
            with open(os.path.join(cartella, 'fatto.json'), 'w', encoding='utf-8') as fh:
                json.dump({'formato': formato, 'errore': str(e)}, fh, ensure_ascii=False)
            raise

    def da_fare_a_parte(self, tipo):
        """Scansione e gruppo leggono il modello intero: con un modello da un milione di triangoli il processo arrivava a
        6 GB di memoria privata e la teneva anche dopo (Harley, 21/12). Si fanno in un processo figlio, che restituisce
        tutto a Windows quando finisce. Il servizio libera prima i suoi modelli, così la scheda video non li tiene doppi."""
        return (tipo in self.imp.get('a_parte', ['scansione', 'gruppo']) and isinstance(self.motore, Motore)
                and not os.environ.get('NG_RICONOSCITORE_FIGLIO'))

    def a_parte(self, cartella, formato):
        self.motore.libera()
        env = dict(os.environ, NG_RICONOSCITORE_FIGLIO='1', NG_RICONOSCITORE_RADICE=self.r)
        fatto = os.path.join(cartella, 'fatto.json')
        if os.path.exists(fatto):
            os.remove(fatto)
        t0 = time.time()
        p = subprocess.run([sys.executable, '-m', 'riconoscitore', 'lavoro', cartella], cwd=os.path.dirname(QUI), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3600,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            with open(fatto, encoding='utf-8') as f:
                esito = json.load(f)
        except (OSError, ValueError):
            esito = {'formato': formato, 'errore': f'il processo del lavoro è finito (codice {p.returncode}) senza fatto.json'}
            with open(fatto, 'w', encoding='utf-8') as f:
                json.dump(esito, f, ensure_ascii=False)
        if 'errore' in esito:
            raise RuntimeError(esito['errore'])
        self.log.info(f'lavoro a parte finito in {time.time() - t0:.1f} s (modelli compresi)')
        return esito

    def scansione(self, cartella):
        self.log.info(f'scansione {os.path.basename(cartella)}')
        if self.da_fare_a_parte('scansione'):
            f = self.a_parte(cartella, scansione.FORMATO)
            return {'scansione': os.path.basename(cartella), 'secondi': f['secondi'], 'conta': f['conta'], 'a_parte': True}
        prog = {'codice': CODICE, 'versione': VERSIONE}
        f = self.con_risposta(cartella, scansione.FORMATO,
                              lambda: scansione.esegui(cartella, self.motore, prog, self.log.info, anteprime=self.imp.get('anteprime_scansione', False)))
        return {'scansione': os.path.basename(cartella), 'secondi': f['secondi'], 'conta': f['conta']}

    def gruppo(self, cartella):
        self.log.info(f'gruppo {os.path.basename(cartella)}')
        if self.da_fare_a_parte('gruppo'):
            f = self.a_parte(cartella, gruppo.FORMATO)
            return {'gruppo': os.path.basename(cartella), 'secondi': f['secondi'], 'tipo': f['tipo'], 'a_parte': True}
        prog = {'codice': CODICE, 'versione': VERSIONE}
        f = self.con_risposta(cartella, gruppo.FORMATO,
                              lambda: gruppo.esegui(cartella, self.motore, prog, self.log.info, anteprime=self.imp.get('anteprime_scansione', False)))
        return {'gruppo': os.path.basename(cartella), 'secondi': f['secondi'], 'tipo': f['tipo']}

    def completa(self, cartella):
        self.log.info(f'completa {os.path.basename(cartella)}')
        f = self.con_risposta(cartella, completa.FORMATO, lambda: completa.esegui(cartella, self.motore, self.log.info))
        self.log.info(f'fatto completa in {f["secondi"]} s: campione {f["campione"]}, coperte ≥60% {f["coperte_60"]}')
        return {'completa': os.path.basename(cartella), 'secondi': f['secondi'], 'coperte_60': f['coperte_60']}

    def fai(self, cartella):
        t = tipo_di(cartella)
        if t == 'completa':
            return self.completa(cartella)
        if t == 'scansione':
            return self.scansione(cartella)
        if t == 'gruppo':
            return self.gruppo(cartella)
        lav = lavoro.leggi_lavoro(cartella)
        self.log.info(f'lavoro {lav["chiave"]}: {len(lav["viste"])} viste, {lav["nfacce"]} triangoli')
        imp = lavoro.impronta(lav, self.fam_doc['versione'], METODO_ZONE)
        self.motore.carica()
        try:
            ris = lavoro.esegui(lav, self.motore, self.fam_doc, self.voci, self.imp, self.imp['anteprime'], self.log.info)
        except Exception as e:  # noqa: BLE001
            if not memoria_esaurita(e) or self.motore.dispositivo == 'cpu':
                raise
            self.log.info('memoria video finita (Forge acceso?): rifaccio questo lavoro sul processore')
            self.motore.carica('cpu')
            ris = lavoro.esegui(lav, self.motore, self.fam_doc, self.voci, self.imp, self.imp['anteprime'], self.log.info)
        z = banco.componi(ris, self.fam_doc, self.voci, {'codice': CODICE, 'versione': VERSIONE}, self.imp, imp, self.motore.dispositivo)
        banco.scrivi_zone(lav['banco'], lav['chiave'], lav['modello'], z)
        self.log.info(f'fatto {lav["chiave"]} in {ris["secondi"]} s: {ris["conta"]} → {lav["banco"]}')
        return {'chiave': lav['chiave'], 'banco': lav['banco'], 'conta': ris['conta'], 'secondi': ris['secondi']}

    def lavora(self):
        while not self.ferma.is_set():
            if self.in_pausa():
                self.motore.libera()
                time.sleep(2)
                continue
            try:
                _p, _n, cartella, _forza = self.coda.get(timeout=5)
            except queue.Empty:
                self.motore.libera_se_fermo(self.imp['libera_dopo_min'])
                continue
            self.in_corso = cartella
            try:
                esito = self.fai(cartella)
                esito['esito'] = 'fatto'
            except Exception as e:  # noqa: BLE001  un lavoro sbagliato non ferma il servizio
                self.log.info(f'ERRORE {cartella}: {e}\n{traceback.format_exc()}')
                esito = {'cartella': cartella, 'esito': 'errore', 'errore': str(e)}
            esito['quando'] = time.strftime('%Y-%m-%dT%H:%M:%S')
            self.fatti.append(esito)
            self.in_coda.discard(cartella)
            self.in_corso = None

    def guarda(self):
        while not self.ferma.is_set():
            if not self.in_pausa():
                for c in self.imp['cartelle']:
                    if os.path.isdir(c):
                        for n in self.serie(c):
                            self.log.info(f'nuovo lavoro in coda: {n}')
            self.ferma.wait(self.imp['controlla_ogni_s'])


def http(ric):
    class Porta(BaseHTTPRequestHandler):
        def _rispondi(self, codice, dati):
            b = json.dumps(dati, ensure_ascii=False).encode()
            self.send_response(codice)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == '/stato':
                return self._rispondi(200, ric.stato())
            self._rispondi(404, {'errore': 'sconosciuto'})

        def do_POST(self):
            try:
                n = int(self.headers.get('Content-Length') or 0)
                d = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return self._rispondi(400, {'errore': 'json non valido'})
            if self.path == '/pausa':
                ric.pausa_http = bool(d.get('pausa', True))
                return self._rispondi(200, ric.stato())
            c = d.get('cartella')
            if not c or not os.path.isdir(c):
                return self._rispondi(400, {'errore': 'cartella mancante o inesistente'})
            if self.path == '/lavoro':
                return self._rispondi(200, {'in_coda': ric.metti(c, forza=True)})
            if self.path == '/serie':
                return self._rispondi(200, {'in_coda': ric.serie(c, forza=bool(d.get('forza')))})
            self._rispondi(404, {'errore': 'sconosciuto'})

        def log_message(self, *a):
            pass

    return ThreadingHTTPServer(('127.0.0.1', ric.imp['porta']), Porta)


def avvia():
    ric = Riconoscitore()
    try:
        srv = http(ric)
    except OSError:
        ric.log.info(f'porta {ric.imp["porta"]} occupata: il riconoscitore è già acceso')
        return 1
    ric.log.info(f'riconoscitore {CODICE} {VERSIONE} acceso su http://127.0.0.1:{ric.imp["porta"]} (radice {ric.r})')
    threading.Thread(target=ric.lavora, daemon=True).start()
    threading.Thread(target=ric.guarda, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    ric.ferma.set()
    return 0
