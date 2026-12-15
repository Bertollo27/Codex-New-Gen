# RICETTA «cassa» delle sagome (scheda oggetti/cassa/scheda.json): FATTURA × COPERCHIO × STATO, dentro l'ingombro
# della forma (L × P × A, metri).
from pezzi import blocco, stato

def crea(valori, L, P, A, seme=0):
    fattura, coperchio = valori['fattura'], valori['coperchio']
    out = []
    s = 0.02                                       # spessore delle tavole
    aperta = coperchio == 'aperto'
    hc = A if aperta else A - s                    # altezza del corpo
    if fattura == 'a tavole':                      # gabbia: listelli con le fessure e i montanti agli spigoli
        n = max(3, round(hc / 0.12))
        for i in range(n):
            z = (i + 0.5) * hc / n
            for sy in (-1, 1): out.append(blocco((0, sy * (P / 2 - s / 2), z), (L, s, hc / n * 0.72)))
            for sx in (-1, 1): out.append(blocco((sx * (L / 2 - s / 2), 0, z), (s, P - 2 * s, hc / n * 0.72)))
        for sx in (-1, 1):
            for sy in (-1, 1): out.append(blocco((sx * (L / 2 - 0.025), sy * (P / 2 - 0.025), hc / 2), (0.045, 0.045, hc)))
        out.append(blocco((0, 0, s / 2), (L - 2 * s, P - 2 * s, s)))
    else:                                          # cassa chiusa: pareti piene e due traversi per lato
        for sy in (-1, 1): out.append(blocco((0, sy * (P / 2 - s / 2), hc / 2), (L, s, hc)))
        for sx in (-1, 1): out.append(blocco((sx * (L / 2 - s / 2), 0, hc / 2), (s, P - 2 * s, hc)))
        out.append(blocco((0, 0, s / 2), (L - 2 * s, P - 2 * s, s)))
        for sx in (-1, 1):
            for sy in (-1, 1): out.append(blocco((sx * L * 0.3, sy * (P / 2 + 0.006), hc / 2), (0.06, 0.012, hc)))
    if aperta: out.append(blocco((0, 0, 0.03), (L * 0.9, P * 0.9, 0.04), 'scuro', 0.002))   # il fondo in ombra, e il coperchio a terra
    if not aperta: out.append(blocco((0, 0, A - s / 2), (L + 0.01, P + 0.01, s)))
    else: out.append(blocco((0, P / 2 + 0.03, 0.15), (L, 0.02, 0.3)).gira('X', -12, (0, P / 2 + 0.03, 0)))
    if fattura == 'con ferri':                     # angolari e una fascia di ferro
        for sx in (-1, 1):
            for sy in (-1, 1):
                out.append(blocco((sx * (L / 2 - 0.03), sy * (P / 2 + 0.002), hc / 2), (0.07, 0.006, hc + 0.004), 'ferri', 0.002))
                out.append(blocco((sx * (L / 2 + 0.002), sy * (P / 2 - 0.03), hc / 2), (0.006, 0.07, hc + 0.004), 'ferri', 0.002))
        out.append(blocco((0, -(P / 2 + 0.008), A - 0.08), (0.08, 0.012, 0.1), 'ferri', 0.002))   # la serratura
    return stato(out, valori['stato'], L, P, A, seme)
