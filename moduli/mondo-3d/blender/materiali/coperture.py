# RICETTA «coperture» della libreria dei materiali (scheda materiali/coperture/scheda.json, Nico 15/12/2026): i tetti
# che non sono di paglia. Procedurale. Una combinazione = FORMA (coppi, scandole di legno, lastre d'ardesia) × RILIEVO
# × TINTA × MUSCHIO. Sui tetti u corre lungo la gronda e v scende verso di lei: i corsi si sovrappongono lungo v.
from nodi import chiudi, coordinate, lin, materiale

# (scuro, chiaro) per forma e tinta, in sRGB 0-255
TINTE = {
    'coppi': {'naturale': ((150, 66, 42), (204, 112, 76)), 'scura': ((96, 44, 32), (148, 74, 52)), 'sbiadita': ((156, 110, 90), (200, 160, 138))},
    'scandole': {'naturale': ((112, 76, 46), (176, 134, 92)), 'scura': ((58, 40, 28), (108, 78, 54)), 'sbiadita': ((112, 108, 100), (170, 164, 152))},
    "lastre d'ardesia": {'naturale': ((46, 52, 60), (98, 106, 116)), 'scura': ((28, 30, 34), (64, 68, 74)), 'sbiadita': ((92, 96, 100), (146, 150, 152))},
}
MISURA = {'coppi': (0.2, 0.36), 'scandole': (0.16, 0.22), "lastre d'ardesia": (0.3, 0.24)}   # larghezza del pezzo e passo del corso (m)
STRATI_RILIEVO = {'integro': [], 'consumato': ['sbeccati'], 'rotto': ['mancanti', 'spostati'], 'bruciato': ['fuliggine', 'mancanti']}

def crea(nome, valori, seme=0):
    forma, rilievo, tinta = valori['forma'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 2.3, seme * 1.1, 0))
    largo, passo = MISURA[forma]

    # ---- i pezzi: corsi lungo v, pezzi sfalsati lungo u (mattoni con la fuga verticale sottile) ----
    b = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=1); L(pos, b.inputs['Vector'])
    for k, v in {'Scale': 1.0, 'Mortar Size': 0.004 if forma != 'coppi' else 0.0, 'Mortar Smooth': 0.0, 'Bias': 0.0, 'Brick Width': largo, 'Row Height': passo}.items():
        b.inputs[k].default_value = v
    b.inputs['Color1'].default_value = (0, 0, 0, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1); b.inputs['Mortar'].default_value = (0, 0, 0, 1)
    caso, fuga = mat('ADD', b.outputs['Color'], 0), b.outputs['Fac']
    corso = mat('FRACT', mat('DIVIDE', V, passo))                           # 0 all'orlo del pezzo di sopra, 1 in fondo
    ombra = soglia(corso, 0.0, 0.18)                                        # l'orlo del corso di sopra fa ombra
    alt = mat('MULTIPLY', corso, 0.6)
    if forma == 'coppi':     # canali tondi: un coppo in su e uno in giù, uno ogni 20 cm
        onda = mat('SINE', mat('MULTIPLY', U, 6.2832 / largo))
        alt = mat('MULTIPLY_ADD', onda, 0.7, alt)
        luce = mat('MULTIPLY_ADD', onda, 0.5, 0.5)
    else:
        luce = mat('ADD', rumore(pos, 8, 3), 0)
        if forma == 'scandole':   # venatura lungo v
            alt = mat('MULTIPLY_ADD', rumore(vec('MULTIPLY', pos, (4.0, 0.2, 1.0)), 18, 4), 0.2, alt)
        alt = mat('MULTIPLY_ADD', fuga, -0.6, alt)

    # ---- RILIEVO ----
    sbeccati = mancanti = spostati = fuliggine = None
    if 'sbeccati' in strati:     # consumato: bordi sbeccati, superficie sbiancata e porosa
        sbeccati = soglia(rumore(pos, 3, 5), 0.42, 0.62)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', sbeccati, rumore(pos, 40, 3)), -0.4, alt)
    if 'mancanti' in strati:     # rotto e bruciato: pezzi caduti, si vede il tavolato scuro sotto
        mancanti = mat('MULTIPLY', mat('GREATER_THAN', caso, 0.86), soglia(rumore(pos, 1.0, 2), 0.35, 0.45))
        alt = mat('MULTIPLY_ADD', mancanti, -1.5, alt)
    if 'spostati' in strati:     # rotto: pezzi scivolati, storti
        spostati = mat('MULTIPLY', mat('GREATER_THAN', caso, 0.7), mat('LESS_THAN', caso, 0.86))
        alt = mat('MULTIPLY_ADD', spostati, mat('MULTIPLY', mat('SUBTRACT', corso, 0.5), 0.8), alt)
    if 'fuliggine' in strati:
        fuliggine = soglia(rumore(pos, 0.8, 3, 0.5), 0.36, 0.52)

    # ---- PITTURA ----
    scuro, chiaro = TINTE[forma][tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.1; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(mat('MULTIPLY_ADD', caso, 0.3, mat('MULTIPLY_ADD', luce, 0.7, mat('MULTIPLY', rumore(pos, 2, 4), 0.3))), rampa.inputs[0])
    colore = misto(misto(rampa.outputs[0], (0.0, 0.0, 0.0, 1), 0.6), rampa.outputs[0], mat('MULTIPLY_ADD', ombra, 0.7, 0.3))
    ruvido = mat('ADD', 0.8 if forma != "lastre d'ardesia" else 0.55, 0)
    if sbeccati:
        colore = misto(colore, lin(tuple(min(255, c + 35) for c in chiaro)), mat('MULTIPLY', sbeccati, 0.6))
    if spostati:
        colore = misto(colore, (0.0, 0.0, 0.0, 1), mat('MULTIPLY', spostati, mat('MULTIPLY', mat('SUBTRACT', 1.0, corso), 0.5)))
    if fuliggine:
        colore = misto(colore, (0.02, 0.018, 0.017, 1), mat('MULTIPLY', fuliggine, 0.9))
    if valori['muschio'] == 'muschio':   # muschio negli orli dei corsi, a cuscinetti
        mu = soglia(mat('MULTIPLY_ADD', mat('SUBTRACT', 1.0, ombra), 0.15, rumore(pos, 2.0, 6, 0.7)), 0.45, 0.58)
        colore = misto(colore, misto(lin((54, 76, 30)), lin((106, 128, 58)), rumore(pos, 25, 4)), mu)
        alt = mat('MULTIPLY_ADD', mu, 0.2, alt)
    if mancanti:
        colore = misto(colore, misto(lin((40, 28, 18)), lin((70, 50, 34)), rumore(vec('MULTIPLY', pos, (0.1, 3.0, 1.0)), 20, 3)), mancanti)
    chiudi(n, L, colore, ruvido, alt, 0.6, 0.012)
    return m
