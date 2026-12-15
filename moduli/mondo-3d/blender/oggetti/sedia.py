# RICETTA «sedia» delle sagome (scheda oggetti/sedia/scheda.json): SCHIENALE × SEDUTA × GAMBE × BRACCIOLI × STATO,
# dentro l'ingombro della forma (L × P × A, metri; A = cima dello schienale). Il davanti guarda verso -y.
from pezzi import blocco, bastone, cuscino, profilo_gamba, stato, tornito

def crea(valori, L, P, A, seme=0):
    schienale, seduta, gambe, braccioli = valori['schienale'], valori['seduta'], valori['gambe'], valori['braccioli']
    S = min(0.46, A * 0.5)                        # altezza della seduta
    g = max(0.03, min(0.045, L * 0.09))           # lato delle gambe
    gx, gy = L / 2 - g / 2, P / 2 - g / 2
    out = []
    # gambe davanti fino alla seduta; dietro i montanti salgono fino in cima
    for sx in (-1, 1):
        if gambe == 'rustiche':
            out.append(bastone((sx * (gx + 0.02), -(gy + 0.02), 0), (sx * (gx - 0.01), -(gy - 0.01), S - 0.03), g * 0.45, punta=0.85))
            out.append(bastone((sx * (gx + 0.02), gy + 0.02, 0), (sx * (gx - 0.01), gy - 0.01, S - 0.03), g * 0.45, punta=0.85))
        elif gambe == 'tornite':
            out.append(tornito((sx * gx, -gy, 0), profilo_gamba(S - 0.03, g / 2 + 0.004, ricco=True)))
            out.append(blocco((sx * gx, gy, (S - 0.03) / 2), (g, g, S - 0.03)))
        else:
            for sy in (-1, 1): out.append(blocco((sx * gx, sy * gy, (S - 0.03) / 2), (g, g, S - 0.03)))
        out.append(blocco((sx * gx, gy, (S + A) / 2), (g, g * 0.9, A - S)).gira('X', -5, (0, gy, S)))   # montante, un po' indietro
        out.append(blocco((sx * gx, 0, 0.14), (0.022, 2 * gy, 0.025)))                                     # piolo di lato
    out.append(blocco((0, -gy, 0.18), (2 * gx, 0.022, 0.025)))
    # la seduta
    if seduta == 'imbottita':
        out.append(blocco((0, 0, S - 0.02), (L, P, 0.04)))
        out.append(cuscino((0, -0.005, S + 0.02), (L - 0.03, P - 0.03, 0.04), 0.35))
    elif seduta == 'impagliata':
        for sx in (-1, 1): out.append(blocco((sx * gx, 0, S - 0.015), (g, P, 0.03)))
        for sy in (-1, 1): out.append(blocco((0, sy * gy, S - 0.015), (L, g, 0.03)))
        out.append(blocco((0, 0, S - 0.012), (L - 2 * g, P - 2 * g, 0.022), 'intreccio', 0.008))
    else: out.append(blocco((0, -0.01, S - 0.015), (L, P + 0.02, 0.03), smusso=0.006))
    # lo schienale fra i montanti, dalla seduta alla cima
    lx = 2 * gx - g
    alti = A - S
    rete = []
    rete.append(blocco((0, gy, A - 0.05), (lx, 0.025, 0.08)))                     # traverso in cima
    if schienale == 'a stecche':
        rete.append(blocco((0, gy, S + 0.12), (lx, 0.022, 0.04)))
        n = 3 if L < 0.5 else 4
        for i in range(n): rete.append(blocco((-lx / 2 + (i + 0.5) * lx / n, gy, (S + 0.14 + A - 0.09) / 2), (0.035, 0.016, A - 0.09 - S - 0.14)))
    elif schienale == 'a pioli':
        for k in range(3): rete.append(blocco((0, gy, S + 0.14 + k * (alti - 0.22) / 3), (lx, 0.02, 0.05)))
    elif schienale == 'pieno':
        rete.append(blocco((0, gy, (S + 0.1 + A - 0.09) / 2), (lx, 0.018, A - 0.09 - S - 0.1)))
    else:   # imbottito: pannello morbido davanti al telaio
        rete.append(blocco((0, gy, S + 0.1), (lx, 0.022, 0.04)))
        rete.append(cuscino((0, gy - 0.02, (S + 0.12 + A - 0.09) / 2), (lx + 0.01, 0.03, A - 0.09 - S - 0.12), 0.2, asse=1))
    out += [p.gira('X', -5, (0, gy, S)) for p in rete]
    if braccioli == 'con braccioli':
        for sx in (-1, 1):
            out.append(blocco((sx * gx, -0.01, S + 0.22), (0.05, 2 * gy + 0.03, 0.03), smusso=0.008))
            out.append(blocco((sx * gx, -gy + 0.02, S + 0.11), (0.03, 0.03, 0.22)))
    return stato(out, valori['stato'], L, P, A, seme)
