# RICETTA «panca» delle sagome (scheda oggetti/panca/scheda.json): STRUTTURA × SEDUTA × STATO, dentro l'ingombro
# della forma (L × P × A, metri; con lo schienale A è la cima dello schienale). Il davanti guarda verso -y.
from mathutils import Matrix
from pezzi import blocco, bastone, estruso, stato

def crea(valori, L, P, A, seme=0):
    struttura, seduta = valori['struttura'], valori['seduta']
    S = min(0.46, A) if struttura != 'con schienale' else min(0.46, A * 0.5)
    sp = 0.045
    py = P if struttura != 'con schienale' else P * 0.8          # profondità della seduta
    cy = -(P - py) / 2                                           # la seduta sta davanti, lo schienale dietro
    out = []
    if seduta == 'due assi':
        for sy in (-1, 1): out.append(blocco((0, cy + sy * py / 4.4, S - sp / 2), (L, py / 2 - 0.01, sp), smusso=0.006))
    else: out.append(blocco((0, cy, S - sp / 2), (L, py, sp), smusso=0.008))
    x = L / 2 - min(0.2, L * 0.12)
    if struttura == 'a quattro gambe':                             # gambe tonde piantate di sbieco nell'asse
        for sx in (-1, 1):
            for sy in (-1, 1): out.append(bastone((sx * (x + 0.06), cy + sy * (py / 2 + 0.03), 0), (sx * x, cy + sy * py / 3, S - sp), 0.022, punta=0.85))
    else:                                                          # fianchi pieni con l'intaglio a V in basso
        h = S - sp
        for sx in (-1, 1):
            punti = [(-py / 2, 0), (-py * 0.12, 0), (0, h * 0.22), (py * 0.12, 0), (py / 2, 0), (py / 2, h), (-py / 2, h)]
            out.append(estruso(punti, 0, 0.04).gira('Z', 90).muovi(Matrix.Translation((sx * x + 0.02, cy, 0))))
        out.append(blocco((0, cy, h - 0.08), (2 * x, 0.025, 0.08)))
    if struttura == 'con schienale':
        for sx in (-1, 1): out.append(blocco((sx * x, P / 2 - 0.03, (S + A) / 2), (0.05, 0.04, A - S)).gira('X', -6, (0, P / 2 - 0.03, S)))
        for z in (A - 0.06, S + (A - S) * 0.45): out.append(blocco((0, P / 2 - 0.03, z), (L - 0.05, 0.025, 0.09)).gira('X', -6, (0, P / 2 - 0.03, S)))
        for sx in (-1, 1): out.append(blocco((sx * x, P / 2 - 0.03, (S - sp) / 2), (0.05, 0.05, S - sp)))
    return stato(out, valori['stato'], L, P, A, seme)

