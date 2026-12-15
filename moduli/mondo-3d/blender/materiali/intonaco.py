# RICETTA «intonaco» della libreria dei materiali (scheda materiali/intonaco/scheda.json, Nico 15/12/2026): intonaco a
# calce e graticcio (travi a vista con l'intonaco fra l'una e l'altra). Procedurale. Una combinazione = FORMA (liscio,
# graticcio) × RILIEVO (integro, consumato = scrostato, rotto = caduto fino ai mattoni, bruciato) × TINTA × UMIDITÀ.
# Sui muri v è l'altezza dal suolo: l'umidità sale dal basso.
from nodi import chiudi, coordinate, lin, materiale, sezione

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'bianca': ((206, 200, 186), (238, 234, 222)), 'ocra': ((196, 154, 92), (226, 192, 132)),
    'rosa': ((196, 146, 126), (228, 186, 164)), 'grigia': ((150, 146, 138), (190, 186, 176)),
}
TRAVE = ((50, 34, 22), (96, 66, 44))
STRATI_RILIEVO = {'integro': [], 'consumato': ['scrostato'], 'rotto': ['scrostato', 'caduto'], 'bruciato': ['fuliggine', 'caduto']}

def crea(nome, valori, seme=0):
    forma, rilievo, tinta = valori['forma'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 3.7, 0, 0))

    # ---- la FORMA ----
    pennellata = rumore(vec('MULTIPLY', pos, (1.0, 0.5, 1.0)), 6, 6, 0.6)       # la calce stesa a mano, a onde
    alt = mat('MULTIPLY', pennellata, 0.25)
    trave = None
    if forma == 'graticcio':
        # montanti ogni 1,2 m, traversi a 1 e 2,2 m, una diagonale per riquadro; travi larghe 18 cm
        um = mat('ABSOLUTE', mat('SUBTRACT', mat('FRACT', mat('DIVIDE', U, 1.2)), 0.5))
        montante = mat('GREATER_THAN', um, 0.5 - 0.09 / 1.2)
        tv = mat('ABSOLUTE', mat('SUBTRACT', mat('FRACT', mat('DIVIDE', V, 1.2)), 0.5))
        traverso = mat('GREATER_THAN', tv, 0.5 - 0.09 / 1.2)
        du = mat('FRACT', mat('DIVIDE', U, 1.2)); dv = mat('FRACT', mat('DIVIDE', V, 1.2))
        diagonale = mat('LESS_THAN', mat('ABSOLUTE', mat('SUBTRACT', du, dv)), 0.065)
        trave = mat('MINIMUM', mat('ADD', mat('ADD', montante, traverso), diagonale), 1.0)
        # la cima del muro (quella che si vede dall'alto) è tutta trave: il disegno della faccia lì non ha senso
        geo = n('ShaderNodeNewGeometry'); q = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], q.inputs[0])
        trave = mat('MAXIMUM', trave, mat('GREATER_THAN', mat('ABSOLUTE', q.outputs[2]), 0.5))
        alt = mat('MULTIPLY_ADD', trave, 0.8, alt)

    # ---- RILIEVO ----
    scrostato = caduto = fuliggine = None
    if 'scrostato' in strati:    # consumato: la calce si sfoglia a chiazze, sotto l'intonaco grezzo più scuro
        scrostato = soglia(rumore(pos, 2.5, 6, 0.7), 0.5, 0.54)
        alt = mat('MULTIPLY_ADD', scrostato, -0.1, alt)
    if 'caduto' in strati:       # rotto: l'intonaco cade a pezzi e lascia vedere i mattoni
        caduto = soglia(rumore(pos, 1.2, 5, 0.7), 0.55, 0.57)
        if trave is not None: caduto = mat('MULTIPLY', caduto, mat('SUBTRACT', 1.0, trave))
        b = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=2); L(pos, b.inputs['Vector'])
        for k, v in {'Scale': 1.0, 'Mortar Size': 0.01, 'Bias': 0.0, 'Brick Width': 0.25, 'Row Height': 0.065}.items(): b.inputs[k].default_value = v
        b.inputs['Color1'].default_value = (0, 0, 0, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1); b.inputs['Mortar'].default_value = (0, 0, 0, 1)
        mattone, fuga_m = mat('ADD', b.outputs['Color'], 0), b.outputs['Fac']
        alt = mat('MULTIPLY_ADD', caduto, mat('MULTIPLY_ADD', fuga_m, -0.4, -0.6), alt)
    if 'fuliggine' in strati:
        fuliggine = soglia(mat('MULTIPLY_ADD', rumore(pos, 0.9, 3, 0.5), 0.8, mat('MULTIPLY', V, 0.08)), 0.38, 0.56)   # il fumo sale

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.2; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.85; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(mat('MULTIPLY_ADD', rumore(pos, 1.5, 4), 0.6, mat('MULTIPLY', pennellata, 0.4)), rampa.inputs[0])
    colore = rampa.outputs[0]
    ruvido = mat('ADD', 0.92, 0)
    if scrostato:
        colore = misto(colore, misto(lin((150, 138, 118)), lin((176, 164, 142)), rumore(pos, 15, 3)), scrostato)
    if trave is not None:
        venat = rumore(vec('MULTIPLY', pos, (0.1, 2.0, 1.0)), 20, 4)
        colore = misto(colore, misto(lin(TRAVE[0]), lin(TRAVE[1]), venat), trave)
    if caduto:
        mat_col = misto(lin((134, 58, 40)), lin((178, 92, 64)), mattone)
        colore = misto(colore, misto(mat_col, lin((180, 170, 150)), fuga_m), caduto)
    if fuliggine:
        colore = misto(colore, (0.02, 0.018, 0.017, 1), mat('MULTIPLY', fuliggine, 0.9))
    if valori['umidita'] == 'umidità':   # l'umidità di risalita: macchie scure e verdastre dal piede del muro, bordo sfrangiato
        risale = soglia(mat('MULTIPLY_ADD', rumore(pos, 3, 4), 0.5, V), 0.55, 0.75)
        umido = mat('SUBTRACT', 1.0, risale)
        colore = misto(colore, misto(lin((96, 98, 74)), lin((70, 74, 60)), rumore(pos, 8, 3)), mat('MULTIPLY', umido, 0.75))
    # la cima del muro tagliato: due fili d'intonaco di 3 cm e in mezzo il cuore di pietrame legato con la malta
    # (sul graticcio la cima è già la trave)
    taglio, bordo = sezione(n, L, mat)
    if trave is None:
        sv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, sv.inputs['Vector']); sv.inputs['Scale'].default_value = 9
        se = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, se.inputs['Vector']); se.inputs['Scale'].default_value = 9
        pietrame = misto(lin((70, 64, 56)), misto(lin((118, 110, 98)), lin((150, 140, 124)), mat('ADD', sv.outputs['Color'], 0)), soglia(se.outputs['Distance'], 0.04, 0.1))
        cuore = mat('MULTIPLY', taglio, mat('GREATER_THAN', bordo, 0.03))
        colore = misto(colore, pietrame, cuore)
        alt = mat('MULTIPLY_ADD', cuore, mat('MULTIPLY', soglia(se.outputs['Distance'], 0.04, 0.1), 0.6), alt)
    colore = misto(colore, lin((40, 34, 28)), mat('MULTIPLY', taglio, mat('LESS_THAN', bordo, 0.008)))   # il filo del muro
    chiudi(n, L, colore, ruvido, alt, 0.5, 0.01)
    return m
