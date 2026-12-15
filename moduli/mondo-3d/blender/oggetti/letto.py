# RICETTA «letto» delle sagome (scheda oggetti/letto/scheda.json): TELAIO × COPERTA × CUSCINI × STATO, dentro
# l'ingombro della forma (L × P × A, metri; L la larghezza, P la lunghezza, la testata verso +y).
from pezzi import blocco, cuscino, profilo_gamba, stato, tornito

def crea(valori, L, P, A, seme=0):
    telaio, coperta, cuscini = valori['telaio'], valori['coperta'], valori['cuscini']
    out = []
    if telaio == 'pagliericcio':                     # un sacco di paglia su un graticcio basso
        piano = 0.12
        out.append(blocco((0, 0, 0.04), (L, P, 0.08)))
    else:
        piano = min(0.45, A * 0.5)
        sp = 0.04
        # le sponde un po' dentro il filo delle gambe: facce che coincidono si vedono nere
        for sx in (-1, 1): out.append(blocco((sx * (L / 2 - sp / 2 - 0.008), 0, piano - 0.12), (sp, P - 0.02, 0.2)))
        for sy in (-1, 1): out.append(blocco((0, sy * (P / 2 - sp / 2 - 0.008), piano - 0.12), (L - 0.02, sp, 0.2)))
        g = 0.07 if telaio == 'a cassone' else 0.09
        for sx in (-1, 1):
            for sy in (-1, 1):
                alto = A if (telaio == 'a colonne' or sy > 0) else piano + 0.15
                if telaio == 'a colonne': out.append(tornito((sx * (L / 2 - g / 2), sy * (P / 2 - g / 2), 0), profilo_gamba(alto, g / 2, ricco=True)))
                else: out.append(blocco((sx * (L / 2 - g / 2), sy * (P / 2 - g / 2), alto / 2), (g, g, alto)))
        out.append(blocco((0, P / 2 - 0.03, (piano + A) / 2 + 0.03), (L - 2 * g, 0.03, A - piano - 0.1)))   # testata
        out.append(blocco((0, -(P / 2 - 0.03), piano + 0.04), (L - 2 * g, 0.03, 0.18)))                      # pediera
    m = 0.14 if telaio != 'pagliericcio' else 0.1                                                           # il materasso
    out.append(cuscino((0, 0, piano + m / 2 - 0.02), (L - 0.1, P - 0.1, m), 0.15, 'imbottitura'))
    top = piano + m
    if coperta != 'nuda':                            # la coperta: tirata (liscia) o disfatta (gonfia e storta, di lato)
        disfatta = coperta == 'disfatta'
        c = cuscino((0.08 if disfatta else 0, -0.08, top - 0.01), (L - 0.04 if not disfatta else L - 0.2, P * 0.66, 0.04), 0.9 if disfatta else 0.2, 'coperta')
        out.append(c.gira('Z', 8, (0, 0, 0)) if disfatta else c)
    n = 2 if cuscini == 'due' and L >= 1.1 else 1
    for i in range(n):
        x = 0 if n == 1 else (i - 0.5) * (L - 0.2) / 2
        out.append(cuscino((x, P / 2 - 0.3, top + 0.02), ((L - 0.2) / n - 0.04, 0.32, 0.08), 0.5, 'imbottitura'))
    return stato(out, valori['stato'], L, P, A, seme)
