"""I due modelli (OWLv2 trova, SAM ritaglia), caricati una volta e tenuti pronti finché servono.

La scheda video del pc2 è una GTX 1060 da 6 GB e la usa anche Forge: il programma la libera da solo dopo
`libera_dopo_min` minuti senza lavori, e se la memoria video non basta rifà il lavoro sul processore.
"""
import gc
import os
import threading
import time

OWL = 'google/owlv2-base-patch16-ensemble'
SAM = 'facebook/sam-vit-base'


class Motore:
    def __init__(self, cartella_modelli, dispositivo='auto', avviso=print):
        self.cartella_modelli = cartella_modelli
        self.voluto = dispositivo
        self.avviso = avviso
        self.dispositivo = None
        self.m = None
        self.ultimo_uso = 0.0
        self.blocco = threading.RLock()

    def _scegli(self):
        import torch
        if self.voluto == 'cpu':
            return 'cpu'
        if torch.cuda.is_available():
            return 'cuda'
        if self.voluto == 'cuda':
            self.avviso('scheda video non trovata da PyTorch: uso il processore')
        return 'cpu'

    def carica(self, dispositivo=None):
        with self.blocco:
            dev = dispositivo or self._scegli()
            if self.m and self.dispositivo == dev:
                return
            self.libera()
            os.environ.setdefault('HF_HOME', self.cartella_modelli)
            # i modelli sono già scaricati in installazione: niente rete durante il lavoro
            os.environ.setdefault('HF_HUB_OFFLINE', '1')
            from transformers import Owlv2ForObjectDetection, Owlv2Processor, SamModel, SamProcessor
            t = time.time()
            self.m = {
                'op': Owlv2Processor.from_pretrained(OWL),
                'om': Owlv2ForObjectDetection.from_pretrained(OWL).eval().to(dev),
                'sp': SamProcessor.from_pretrained(SAM),
                'sm': SamModel.from_pretrained(SAM).eval().to(dev),
            }
            self.dispositivo = dev
            self.avviso(f'modelli caricati su {dev} in {time.time() - t:.1f} s')

    def libera(self):
        with self.blocco:
            if not self.m:
                return
            self.m = None
            gc.collect()
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception as e:  # noqa: BLE001  liberare non deve mai fermare il servizio
                self.avviso(f'liberando la memoria video: {e}')
            self.avviso('modelli tolti dalla memoria')
            self.dispositivo = None

    def libera_se_fermo(self, minuti):
        with self.blocco:
            if self.m and time.time() - self.ultimo_uso > minuti * 60:
                self.libera()

    def trova(self, immagine, parole, soglia):
        """OWLv2: [(indice parola, punteggio, [x0, y0, x1, y1] in pixel dell'immagine)]."""
        import torch
        m = self.m
        self.ultimo_uso = time.time()
        with torch.no_grad():
            inp = m['op'](text=[parole], images=immagine, return_tensors='pt').to(self.dispositivo)
            out = m['om'](**inp)
            r = m['op'].post_process_grounded_object_detection(
                out, threshold=soglia, target_sizes=[(immagine.height, immagine.width)])[0]
        return [(int(l), float(s), [float(v) for v in b]) for b, s, l in zip(r['boxes'].cpu(), r['scores'].cpu(), r['labels'].cpu())]

    def ritaglia(self, immagine, riquadri):
        """SAM: una maschera (array bool alto×largo) per riquadro."""
        import torch
        m = self.m
        self.ultimo_uso = time.time()
        out = []
        # a gruppi di 16 riquadri: con la 1060 tiene bassa la memoria video
        for i in range(0, len(riquadri), 16):
            with torch.no_grad():
                si = m['sp'](immagine, input_boxes=[riquadri[i:i + 16]], return_tensors='pt').to(self.dispositivo)
                so = m['sm'](**si, multimask_output=False)
                M = m['sp'].image_processor.post_process_masks(
                    so.pred_masks.cpu(), si['original_sizes'].cpu(), si['reshaped_input_sizes'].cpu())[0][:, 0].numpy()
            out.extend(M)
        return out

    def ritaglia_punti(self, immagine, punti):
        """SAM con un punto positivo per oggetto: (maschere [k, 3, alto, largo] bool, punteggi iou [k, 3])."""
        import numpy as np
        import torch
        m = self.m
        self.ultimo_uso = time.time()
        Ms, Ss = [], []
        for i in range(0, len(punti), 8):
            with torch.no_grad():
                si = m['sp'](immagine, input_points=[[[p] for p in punti[i:i + 8]]], return_tensors='pt').to(self.dispositivo)
                so = m['sm'](**si, multimask_output=True)
                M = m['sp'].image_processor.post_process_masks(
                    so.pred_masks.cpu(), si['original_sizes'].cpu(), si['reshaped_input_sizes'].cpu())[0].numpy()
            Ms.append(M)
            Ss.append(so.iou_scores[0].float().cpu().numpy())
        return np.concatenate(Ms), np.concatenate(Ss)


def memoria_esaurita(e):
    return 'out of memory' in str(e).lower() or type(e).__name__ == 'OutOfMemoryError'
