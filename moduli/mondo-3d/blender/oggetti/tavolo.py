# RICETTA «tavolo» delle sagome (scheda oggetti/tavolo/scheda.json): PIANO × GAMBE × TRAVERSE × STATO, dentro
# l'ingombro della forma (L × P × A, metri). Il materiale lo dà la libreria sul tipo tavolo.
import math
from mathutils import Matrix
from pezzi import blocco, bastone, disco, estruso, profilo_gamba, stato, tornito

def crea(valori, L, P, A, seme=0):
    piano, gambe, traverse = valori['piano'], valori['gambe'], valori['traverse']
    sp = {'assi': 0.04, 'spesso': 0.08, 'rotondo': 0.04}[piano]
    sporge = {'assi': 0.05, 'spesso': 0.1, 'rotondo': 0.12}[piano]
    h = A - sp                                    # dove finiscono le gambe
    out = []
    if piano == 'rotondo': out.append(disco((0, 0, A - sp / 2), L / 2, P / 2, sp))
    else: out.append(blocco((0, 0, A - sp / 2), (L, P, sp), smusso=0.006 if piano == 'assi' else 0.015))
    # dove stanno le gambe: dentro il piano di quanto sporge (sui tondi un po' di più, per stare sotto il bordo)
    gx, gy = L / 2 - sporge, P / 2 - sporge
    if piano == 'rotondo': gx, gy = gx * 0.72, gy * 0.72
    g = min(0.08, max(0.05, min(L, P) * 0.07))    # lato della gamba
    if gambe == 'a cavalletto':                   # due cavalletti alle teste e la traversa lunga in mezzo
        for sx in (-1, 1):
            x = sx * gx
            out.append(blocco((x, 0, h / 2), (0.05, P * 0.35, h)))
            out.append(blocco((x, 0, 0.04), (0.07, P - 0.1, 0.08)))
            out.append(blocco((x, 0, h - 0.03), (0.07, P - 0.12, 0.06)))
        out.append(blocco((0, 0, h * 0.35), (2 * gx + 0.1, 0.05, 0.07)))
    elif gambe == 'a X':                          # gambe incrociate alle teste
        for sx in (-1, 1):
            for sy in (-1, 1):
                out.append(bastone((sx * gx, sy * gy, 0), (sx * gx, -sy * gy, h), g * 0.45))
        out.append(blocco((0, 0, h * 0.5), (2 * gx, 0.05, 0.05)))
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                if gambe == 'tornite': out.append(tornito((sx * gx, sy * gy, 0), profilo_gamba(h, g / 2 + 0.005)))
                else: out.append(blocco((sx * gx, sy * gy, h / 2), (g, g, h)))
    if traverse == 'basse' and gambe != 'a cavalletto':
        for sy in (-1, 1): out.append(blocco((0, sy * gy, 0.15), (2 * gx, 0.03, 0.04)))
        out.append(blocco((0, 0, 0.15), (0.03, 2 * gy, 0.04)))
    if traverse == 'fascia' and gambe in ('dritte', 'tornite'):   # la fascia sotto il piano, intagliata ad archetti
        fa = 0.09
        for sy in (-1, 1):
            punti = [(-gx, fa), (gx, fa)] + [(gx - t / 40 * 2 * gx, 0.025 * abs(math.sin(4 * math.pi * t / 40))) for t in range(41)]
            out.append(estruso(punti, sy * gy - 0.012, 0.024).muovi(Matrix.Translation((0, 0, h - fa))))
        for sx in (-1, 1): out.append(blocco((sx * gx, 0, h - fa / 2), (0.024, 2 * gy, fa)))
    return stato(out, valori['stato'], L, P, A, seme)
