"""Uso (dalla cartella d'installazione, con l'ambiente venv):
  python -m riconoscitore servizio            acceso e residente (lo lancia l'attività «NG Riconoscitore zone» all'accesso)
  python -m riconoscitore lavoro <cartella>   un lavoro solo, subito, senza servizio
  python -m riconoscitore serie <cartella>    tutti i lavori nuovi o cambiati della cartella (--forza: anche quelli già fatti)
  python -m riconoscitore verifica            controlla ambiente, scheda video e modelli; ultima riga «OK» se tutto va
"""
import json
import sys

from . import CODICE, VERSIONE


def verifica():
    import os
    import time
    from .servizio import Riconoscitore
    ric = Riconoscitore()
    import torch
    print(f'{CODICE} {VERSIONE} · radice {ric.r}')
    print(f'torch {torch.__version__} · CUDA {torch.version.cuda} · scheda video: {torch.cuda.is_available()}')
    if torch.cuda.is_available():
        print(f'  {torch.cuda.get_device_name(0)} · architetture {torch.cuda.get_arch_list()}')
    t = time.time()
    ric.motore.carica()
    from PIL import Image
    im = Image.new('RGB', (960, 960), (200, 180, 160))
    ric.motore.trova(im, ['a hand', 'a dress'], 0.1)
    ric.motore.ritaglia(im, [[100, 100, 500, 500]])
    print(f'prova dei modelli su {ric.motore.dispositivo}: {time.time() - t:.1f} s')
    if ric.motore.dispositivo == 'cuda':
        print(f'memoria video massima: {torch.cuda.max_memory_allocated() / 2**20:.0f} MB')
    print('cartelle guardate:', ric.imp['cartelle'] or 'nessuna', '· esistono:', [os.path.isdir(c) for c in ric.imp['cartelle']])
    print('OK')
    return 0


def main(a):
    if not a or a[0] in ('-h', '--help', 'aiuto'):
        print(__doc__)
        return 0
    if a[0] == 'servizio':
        from .servizio import avvia
        return avvia()
    if a[0] == 'verifica':
        return verifica()
    if a[0] in ('lavoro', 'serie') and len(a) > 1:
        from .servizio import Riconoscitore, trova_lavori
        ric = Riconoscitore()
        forza = '--forza' in a or a[0] == 'lavoro'
        cartelle = [a[1]] if a[0] == 'lavoro' else [c for c in trova_lavori(a[1]) if forza or not ric.gia_fatto(c)]
        print(f'{len(cartelle)} lavori')
        errori = 0
        for c in cartelle:
            try:
                print(json.dumps(ric.fai(c), ensure_ascii=False))
            except Exception as e:  # noqa: BLE001  in serie un modello sbagliato non ferma gli altri
                errori += 1
                print(f'ERRORE {c}: {e}')
        return 1 if errori else 0
    print(__doc__)
    return 2


sys.exit(main(sys.argv[1:]))
