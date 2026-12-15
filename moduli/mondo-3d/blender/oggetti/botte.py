# RICETTA «botte» delle sagome (scheda oggetti/botte/scheda.json): FORMA × CERCHI × COPERCHIO × STATO, dentro
# l'ingombro della forma (L × P × A, metri). In piedi se è più alta che larga, altrimenti coricata lungo x su due zeppe.
import math
from mathutils import Matrix
from pezzi import blocco, stato, tornito

def crea(valori, L, P, A, seme=0):
    forma, cerchi, coperchio = valori['forma'], valori['cerchi'], valori['coperchio']
    coricata = L > A * 1.1
    h, R = (L, min(P, A) / 2) if coricata else (A, min(L, P) / 2)
    pancia = 0.18 if forma == 'panciuta' else 0.03
    raggio = lambda z: R * (1 - pancia + pancia * math.sin(math.pi * z / h))
    n = 14
    profilo = [(raggio(h * i / n), h * i / n) for i in range(n + 1)]
    corpo = tornito((0, 0, 0), profilo, seg=28)
    out = [corpo]
    fondo = 0.035
    if coperchio == 'aperto' and not coricata:   # niente coperchio: il bordo delle doghe e dentro, in ombra, il vino
        bordo = raggio(h) * 0.93
        out = [tornito((0, 0, 0), profilo + [(bordo, h), (bordo, h - 0.08)], seg=28)]
        out.append(tornito((0, 0, h - 0.081), [(bordo, 0), (bordo, 0.002)], 'scuro', 28))
    else: out.append(tornito((0, 0, h - fondo), [(raggio(h) * 0.92, 0), (raggio(h) * 0.92, fondo + 0.004)], seg=28))
    ruolo = 'cerchi' if cerchi == 'di ferro' else 'principale'
    spessore = 0.008 if cerchi == 'di ferro' else 0.014
    for t in (0.06, 0.24, 0.76, 0.94):
        z = h * t
        out.append(tornito((0, 0, z - 0.02), [(raggio(z) + spessore, 0), (raggio(z) + spessore, 0.04 if cerchi == 'di ferro' else 0.05)], ruolo, 28))
    if coricata:   # sdraiata lungo x, appoggiata su due zeppe
        for p in out: p.muovi(Matrix.Translation((-h / 2, 0, R)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        for x in (-h * 0.3, h * 0.3): out.append(blocco((x, 0, 0.04), (0.08, R * 1.6, 0.08)))
    return stato(out, valori['stato'], L, P, A, seme)
