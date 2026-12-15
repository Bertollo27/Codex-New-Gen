# RICETTA «tessuti» della libreria dei materiali (scheda materiali/tessuti/scheda.json, Nico 15/12/2026): stoffe, cuoio,
# pelliccia conciata e corda degli oggetti (tappeti, tende, sacchi, bandiere, coperte). Procedurale. Una combinazione =
# TESSUTO × RILIEVO (integro, consumato = liso, rotto = strappato, bruciato) × TINTA × MOTIVO. Dall'alto la trama dei
# fili non si vede: contano pieghe, pelo, grana e colore.
from nodi import chiudi, coordinate, lin, materiale

NATURALI = {  # (scuro, chiaro) in sRGB 0-255: il colore del tessuto senza tinta
    'tela grezza': ((156, 140, 112), (206, 192, 162)), 'lana': ((122, 100, 76), (190, 168, 136)),
    'velluto': ((84, 30, 34), (140, 56, 60)), 'cuoio': ((84, 52, 30), (150, 104, 66)),
    'pelliccia': ((70, 52, 36), (168, 140, 108)), 'corda': ((136, 112, 74), (196, 172, 126)),
}
TINTE = {'rossa': ((112, 30, 26), (176, 64, 52)), 'verde': ((40, 70, 38), (88, 124, 72)), 'blu': ((30, 44, 86), (70, 92, 146)),
         'nera': ((22, 20, 20), (62, 58, 56)), 'bianca': ((196, 190, 176), (240, 236, 226))}
RUVIDO = {'tela grezza': 0.95, 'lana': 1.0, 'velluto': 0.55, 'cuoio': 0.6, 'pelliccia': 0.9, 'corda': 0.95}
STRATI_RILIEVO = {'integro': [], 'consumato': ['liso'], 'rotto': ['liso', 'strappi'], 'bruciato': ['bruciature', 'strappi']}

def crea(nome, valori, seme=0):
    tessuto, rilievo, tinta, motivo = valori['tessuto'], valori['rilievo'], valori['tinta'], valori['motivo']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 2.9, seme * 4.1, 0))

    # ---- il TESSUTO: pieghe morbide, pelo, grana ----
    pieghe = rumore(vec('MULTIPLY', pos, (0.4, 1.0, 1.0)), 1.6, 3, 0.4)
    alt = mat('MULTIPLY', pieghe, 0.8)
    tono = mat('MULTIPLY_ADD', pieghe, 0.6, 0.15)
    if tessuto == 'tela grezza':     # trama a fili, appena visibile, e nodi di filo grosso
        trama = mat('MULTIPLY', mat('SINE', mat('MULTIPLY', U, 400.0)), mat('SINE', mat('MULTIPLY', V, 400.0)))
        tono = mat('MULTIPLY_ADD', trama, 0.08, mat('MULTIPLY_ADD', rumore(vec('MULTIPLY', pos, (0.05, 1.0, 1.0)), 40, 2), 0.2, tono))
    elif tessuto == 'lana':          # pelo corto, a fiocchi
        fiocchi = rumore(pos, 25, 6, 0.8)
        alt = mat('MULTIPLY_ADD', fiocchi, 0.2, alt); tono = mat('MULTIPLY_ADD', fiocchi, 0.3, tono)
    elif tessuto == 'velluto':       # il pelo cambia verso e fa lucido e scuro a chiazze
        verso = rumore(pos, 2.5, 3)
        tono = mat('MULTIPLY_ADD', verso, 0.6, mat('MULTIPLY', tono, 0.6))
    elif tessuto == 'cuoio':         # grana a puntini, pieghe più dure, bordi scuri
        gr = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, gr.inputs['Vector']); gr.inputs['Scale'].default_value = 60
        alt = mat('MULTIPLY_ADD', soglia(gr.outputs['Distance'], 0.0, 0.2), 0.15, alt)
        tono = mat('MULTIPLY_ADD', rumore(pos, 4, 5), 0.4, tono)
    elif tessuto == 'pelliccia':     # ciocche di pelo in un verso, con le punte più chiare
        ciocche = rumore(vec('MULTIPLY', pos, (0.12, 1.0, 1.0)), 14, 5, 0.7)
        giro = rumore(pos, 1.2, 2)
        alt = mat('MULTIPLY_ADD', ciocche, 0.7, alt); tono = mat('MULTIPLY_ADD', ciocche, 0.7, mat('MULTIPLY_ADD', giro, 0.3, 0.0))
    else:                            # corda: trefoli attorcigliati, righe oblique lungo u
        tref = mat('SINE', mat('MULTIPLY', mat('ADD', U, mat('MULTIPLY', V, 1.6)), 90.0))
        alt = mat('MULTIPLY_ADD', tref, 0.4, alt); tono = mat('MULTIPLY_ADD', tref, 0.6, tono)

    # ---- MOTIVO ----
    righe = None
    if motivo == 'a righe':
        righe = mat('GREATER_THAN', mat('FRACT', mat('DIVIDE', V, 0.24)), 0.7)
    elif motivo == 'a quadri':
        righe = mat('MAXIMUM', mat('GREATER_THAN', mat('FRACT', mat('DIVIDE', V, 0.2)), 0.75), mat('GREATER_THAN', mat('FRACT', mat('DIVIDE', U, 0.2)), 0.75))

    # ---- RILIEVO ----
    liso = strappi = bruc = None
    if 'liso' in strati:         # consumato: il tessuto si assottiglia, il colore sbiadisce, il pelo se ne va
        liso = soglia(rumore(pos, 2.4, 5), 0.4, 0.6)
        alt = mat('MULTIPLY_ADD', liso, -0.3, alt)
    if 'strappi' in strati:      # rotto e bruciato: buchi e strappi sfilacciati
        strappi = soglia(rumore(vec('MULTIPLY', pos, (0.6, 1.4, 1.0)), 2.2, 6, 0.75), 0.6, 0.62)
        alt = mat('MULTIPLY_ADD', strappi, -1.5, alt)
    if 'bruciature' in strati:   # bruciato: bordi anneriti attorno agli strappi, macchie di bruciato
        bruc = soglia(rumore(vec('MULTIPLY', pos, (0.6, 1.4, 1.0)), 2.2, 6, 0.75), 0.44, 0.6)

    # ---- PITTURA ----
    scuro, chiaro = NATURALI[tessuto] if tinta == 'naturale' else TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.15; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    if righe is not None:        # le righe nel colore chiaro di base, o scure sulla stoffa chiara
        colore = misto(colore, lin(NATURALI['tela grezza'][1]) if tinta != 'naturale' else lin((96, 42, 34)), mat('MULTIPLY', righe, 0.85))
    ruvido = mat('ADD', RUVIDO[tessuto], 0)
    if liso:
        colore = misto(colore, lin(tuple(min(255, int(c * 0.5 + 110)) for c in chiaro)), mat('MULTIPLY', liso, 0.85))
    if bruc:
        colore = misto(colore, misto((0.02, 0.016, 0.012, 1), lin((96, 60, 30)), soglia(rumore(pos, 12, 3), 0.5, 0.7)), bruc)
    if strappi:
        colore = misto(colore, (0.01, 0.009, 0.008, 1), strappi)
    chiudi(n, L, colore, ruvido, alt, 0.5, 0.01)
    return m
