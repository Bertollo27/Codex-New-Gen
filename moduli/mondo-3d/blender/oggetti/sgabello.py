# RICETTA «sgabello» delle sagome (scheda oggetti/sgabello/scheda.json): SEDUTA × GAMBE × STATO, dentro l'ingombro
# della forma (L × P × A, metri).
import math
from pezzi import blocco, bastone, disco, stato

def crea(valori, L, P, A, seme=0):
    seduta, gambe = valori['seduta'], valori['gambe']
    sp = 0.035
    out = [disco((0, 0, A - sp / 2), L / 2, P / 2, sp) if seduta == 'tonda' else blocco((0, 0, A - sp / 2), (L, P, sp), smusso=0.008)]
    if gambe == 'tre divaricate':
        for k in range(3):
            a = math.radians(90 + 120 * k)
            alto, basso = (math.cos(a) * L * 0.28, math.sin(a) * P * 0.28), (math.cos(a) * L * 0.47, math.sin(a) * P * 0.47)
            out.append(bastone((*basso, 0), (*alto, A - sp), 0.017, punta=0.9))
    else:
        g, gx, gy = 0.035, L / 2 - 0.04, P / 2 - 0.04
        if seduta == 'tonda': gx, gy = gx * 0.7, gy * 0.7
        for sx in (-1, 1):
            for sy in (-1, 1): out.append(blocco((sx * gx, sy * gy, (A - sp) / 2), (g, g, A - sp)))
            out.append(blocco((sx * gx, 0, 0.13), (0.02, 2 * gy, 0.025)))
        for sy in (-1, 1): out.append(blocco((0, sy * gy, 0.2), (2 * gx, 0.02, 0.025)))
    return stato(out, valori['stato'], L, P, A, seme)
