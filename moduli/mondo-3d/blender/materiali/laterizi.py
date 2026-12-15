# RICETTA «laterizi» della libreria dei materiali (scheda materiali/laterizi/scheda.json, Nico 15/12/2026): mattoni e
# cotto. Procedurale. Una combinazione = POSA (a correre, a spina di pesce, cotto quadro) × RILIEVO × TINTA × MUSCHIO.
# Sui muri u corre lungo il muro e v sale: i mattoni a correre stanno in file orizzontali.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'rossa': ((128, 52, 36), (186, 92, 64)), 'arancio': ((168, 90, 52), (214, 140, 92)),
    'scura': ((76, 36, 28), (128, 64, 48)), 'gialla': ((176, 140, 90), (222, 190, 134)),
}
MALTA = (196, 186, 166)
STRATI_RILIEVO = {'integro': [], 'consumato': ['smussati'], 'rotto': ['crepe', 'mancanti'], 'bruciato': ['fuliggine', 'crepe']}

def crea(nome, valori, seme=0):
    posa, rilievo, tinta = valori['posa'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 5.3, seme * 1.9, 0))

    # ---- la POSA ----
    if posa == 'a spina di pesce':
        # due mattoni a 45°, uno sì e uno no: due trame a mattoni ruotate, scelte a scacchi lungo la diagonale
        r1 = n('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); L(pos, r1.inputs['Vector']); r1.inputs['Angle'].default_value = 0.785
        r2 = n('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); L(pos, r2.inputs['Vector']); r2.inputs['Angle'].default_value = -0.785
        bs = []
        for r in (r1, r2):
            b = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=1, squash=1.0, squash_frequency=1); L(r.outputs[0], b.inputs['Vector'])
            for k, v in {'Scale': 1.0, 'Mortar Size': 0.008, 'Mortar Smooth': 0.1, 'Bias': 0.0, 'Brick Width': 0.24, 'Row Height': 0.12}.items(): b.inputs[k].default_value = v
            b.inputs['Color1'].default_value = (0, 0, 0, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1); b.inputs['Mortar'].default_value = (0, 0, 0, 1)
            bs.append(b)
        diag = mat('GREATER_THAN', mat('FRACT', mat('DIVIDE', mat('ADD', U, V), 0.34)), 0.5)
        caso = mat('ADD', mat('ADD', mat('MULTIPLY', bs[0].outputs['Color'], diag), mat('MULTIPLY', bs[1].outputs['Color'], mat('SUBTRACT', 1.0, diag))), 0)
        malta = mat('ADD', mat('MULTIPLY', bs[0].outputs['Fac'], diag), mat('MULTIPLY', bs[1].outputs['Fac'], mat('SUBTRACT', 1.0, diag)))
    else:
        largo, alto, fuga = (0.25, 0.065, 0.01) if posa == 'a correre' else (0.3, 0.3, 0.008)
        b = n('ShaderNodeTexBrick', offset=0.5 if posa == 'a correre' else 0.0, offset_frequency=2, squash=1.0, squash_frequency=1); L(pos, b.inputs['Vector'])
        for k, v in {'Scale': 1.0, 'Mortar Size': fuga, 'Mortar Smooth': 0.2, 'Bias': 0.0, 'Brick Width': largo, 'Row Height': alto}.items(): b.inputs[k].default_value = v
        b.inputs['Color1'].default_value = (0, 0, 0, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1); b.inputs['Mortar'].default_value = (0, 0, 0, 1)
        caso, malta = mat('ADD', b.outputs['Color'], 0), b.outputs['Fac']

    # ---- RILIEVO ----
    grana = rumore(pos, 60, 6, 0.7)
    alt = mat('MULTIPLY_ADD', malta, -0.8, mat('MULTIPLY', grana, 0.15))
    smussati = crepe = mancanti = fuliggine = None
    if 'smussati' in strati:     # consumato: spigoli mangiati, mattoni scavati e sbiaditi
        smussati = soglia(rumore(pos, 3, 5), 0.38, 0.6)
        alt = mat('MULTIPLY_ADD', smussati, -0.3, mat('MULTIPLY_ADD', mat('MULTIPLY', smussati, grana), 0.3, alt))
    if 'crepe' in strati:
        cv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, cv.inputs['Vector']); cv.inputs['Scale'].default_value = 2.5
        crepe = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.0, 0.04)), soglia(rumore(pos, 1.2, 3), 0.36, 0.46))
        alt = mat('MULTIPLY_ADD', crepe, -0.8, alt)
    if 'mancanti' in strati:     # rotto: mattoni saltati, il buio dietro
        mancanti = mat('GREATER_THAN', caso, 0.8)
        alt = mat('MULTIPLY_ADD', mancanti, -1.5, alt)
    if 'fuliggine' in strati:
        fuliggine = soglia(rumore(pos, 0.8, 3, 0.5), 0.34, 0.52)

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.1; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(mat('MULTIPLY_ADD', caso, 0.6, mat('MULTIPLY_ADD', grana, 0.3, mat('MULTIPLY', rumore(pos, 4, 3), 0.25))), rampa.inputs[0])
    colore = rampa.outputs[0]
    ruvido = mat('ADD', 0.85, 0)
    if smussati:
        colore = misto(colore, lin(tuple(min(255, c + 40) for c in chiaro)), mat('MULTIPLY', smussati, 0.85))
    colore = misto(colore, misto(lin(MALTA), lin(tuple(c * 0.7 for c in MALTA)), rumore(pos, 20, 3)), malta)
    if crepe:
        colore = misto(colore, (0.012, 0.01, 0.009, 1), crepe)
    if fuliggine:
        colore = misto(colore, (0.02, 0.018, 0.017, 1), mat('MULTIPLY', fuliggine, 0.9))
    if valori['muschio'] == 'muschio':   # muschio nelle fughe e verso terra
        mu = mat('MAXIMUM', mat('MULTIPLY', malta, soglia(rumore(pos, 1.4, 3), 0.35, 0.5)), soglia(rumore(pos, 2.4, 6, 0.7), 0.52, 0.62))
        colore = misto(colore, misto(lin((52, 74, 30)), lin((98, 122, 54)), rumore(pos, 30, 4)), mu)
    if mancanti:
        colore = misto(colore, (0.01, 0.008, 0.007, 1), mancanti)
    chiudi(n, L, colore, ruvido, alt, 0.5, 0.008)
    return m
