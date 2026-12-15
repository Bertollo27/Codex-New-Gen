# RICETTA «legno» della libreria dei materiali (scheda materiali/legno-lavorato/scheda.json, Nico 15/12/2026): il legno
# degli OGGETTI (tavoli, sedie, armadi, casse, porte, botti). Procedurale, nessuna immagine di partenza. Una combinazione
# = TAGLIO (massello, tavole, doghe) × RILIEVO × TINTA × FINITURA × VERNICE. Sugli oggetti le coordinate seguono il pezzo
# (nodi.coordinate): u corre lungo il lato più lungo, quindi la venatura va lungo la gamba e le doghe girano intorno
# alla botte. Misure in metri.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'miele': ((112, 70, 36), (192, 142, 92)), 'chiara': ((150, 116, 78), (222, 190, 146)),
    'grigia': ((92, 86, 78), (160, 150, 136)), 'scura': ((46, 28, 18), (104, 68, 42)),
    'rossiccia': ((98, 44, 22), (170, 94, 54)),
}
VERNICI = {'rossa': (150, 52, 40), 'verde': (70, 104, 66), 'azzurra': (92, 126, 140), 'bianca': (214, 206, 186)}
FINITURE = {'grezza': (0.9, 1.6), 'piallata': (0.6, 1.0), 'cerata': (0.28, 0.6)}   # ruvidezza, forza della fibra in rilievo
TAGLI = {'massello': None, 'tavole': (0.18, 3.0), 'doghe': (0.11, 9.0)}             # larghezza e lunghezza dei pezzi (m)
STRATI_RILIEVO = {'integro': [], 'consumato': ['spigoli'], 'rotto': ['spigoli', 'crepe', 'schegge'], 'bruciato': ['carbone', 'scaglie']}

def crea(nome, valori, seme=0):
    taglio, rilievo, tinta, finitura = valori['taglio'], valori['rilievo'], valori['tinta'], valori['finitura']
    vernice = None if valori['vernice'] == 'nessuna' else valori['vernice']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    if taglio == 'doghe':        # le doghe corrono in altezza (v) e si affiancano lungo il giro: si scambiano u e v
        sc = n('ShaderNodeCombineXYZ'); L(V, sc.inputs[0]); L(U, sc.inputs[1]); pos = sc.outputs[0]
    pos = vec('ADD', pos, (seme * 3.1, seme * 1.7, 0))
    rough, forza = FINITURE[finitura]

    # ---- il TAGLIO: pezzi (caso 0-1 per pezzo) e fughe ----
    if TAGLI[taglio]:
        largo, lungo = TAGLI[taglio]
        posa = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=1)
        L(pos, posa.inputs['Vector'])
        for k, v in {'Scale': 1.0, 'Mortar Size': 0.005, 'Mortar Smooth': 0.2, 'Bias': 0.0, 'Brick Width': lungo, 'Row Height': largo}.items():
            posa.inputs[k].default_value = v
        posa.inputs['Color1'].default_value = (0, 0, 0, 1); posa.inputs['Color2'].default_value = (1, 1, 1, 1); posa.inputs['Mortar'].default_value = (0, 0, 0, 1)
        caso, fuga = mat('ADD', posa.outputs['Color'], 0), posa.outputs['Fac']
    else:
        caso, fuga = mat('ADD', rumore(pos, 0.4, 1), 0), None

    # ---- la venatura lungo u: anelli stirati, fibra fine; ogni pezzo spostato del suo caso ----
    # nel massello il pezzo è uno solo: spostamento fisso, se no gli anelli si piegano a occhi lungo il pezzo
    spost = n('ShaderNodeCombineXYZ'); k = mat('MULTIPLY', caso if fuga else 0.5, 23.0 + seme); L(k, spost.inputs[0]); L(k, spost.inputs[1])
    vv = n('ShaderNodeVectorMath', operation='ADD'); L(vec('MULTIPLY', pos, (0.12, 1.6, 1.0)), vv.inputs[0]); L(spost.outputs[0], vv.inputs[1])
    onda = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SAW'); L(vv.outputs[0], onda.inputs['Vector'])
    for kk, v in {'Scale': 4.0, 'Distortion': 3.0, 'Detail': 2, 'Detail Scale': 0.8}.items(): onda.inputs[kk].default_value = v
    ven = onda.outputs['Fac']
    fibra = rumore(vec('MULTIPLY', pos, (0.04, 4.0, 1.0)), 40, 6)
    tono = mat('MULTIPLY_ADD', ven, 0.55, mat('MULTIPLY', fibra, 1.0))
    tono = mat('MULTIPLY_ADD', mat('SUBTRACT', caso, 0.5), 0.7, tono)
    alt = mat('MULTIPLY', mat('ADD', ven, mat('MULTIPLY', fibra, 0.5)), 0.03 * forza)

    # ---- RILIEVO ----
    spigoli = crepe = schegge = carbone = scaglie = None
    if 'spigoli' in strati:      # consumato: il legno tenero si scava dove si tocca, la fibra resta in rilievo
        spigoli = soglia(rumore(vec('MULTIPLY', pos, (0.5, 2.0, 1.0)), 2.2, 6), 0.42, 0.66)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', mat('SUBTRACT', 1.0, ven), spigoli), -0.12, alt)
    if 'crepe' in strati:        # rotto: spaccature lungo la fibra
        vor = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.12, 2.5, 1.0)), vor.inputs['Vector']); vor.inputs['Scale'].default_value = 5
        crepe = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(vor.outputs['Distance'], 0.0, 0.06)), soglia(rumore(pos, 1.3, 3), 0.4, 0.48))
        alt = mat('MULTIPLY_ADD', crepe, -1.2, alt)
    if 'schegge' in strati:      # rotto: pezzi saltati via, il legno chiaro e fresco sotto
        schegge = soglia(rumore(vec('MULTIPLY', pos, (0.4, 1.5, 1.0)), 3.0, 5, 0.7), 0.66, 0.69)
        alt = mat('MULTIPLY_ADD', schegge, -0.7, alt)
    if 'carbone' in strati:      # bruciato: zone carbonizzate
        fuoco = mat('MULTIPLY_ADD', rumore(pos, 1.8, 3, 0.5), 0.8, mat('MULTIPLY', caso, 0.25))
        carbone = soglia(fuoco, 0.5, 0.58)
    if 'scaglie' in strati:      # bruciato: il carbone a scaglie
        sv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.5, 1.4, 1.0)), sv.inputs['Vector']); sv.inputs['Scale'].default_value = 12
        scaglie = soglia(sv.outputs['Distance'], 0.0, 0.06)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', mat('SUBTRACT', scaglie, 1.0), carbone), 1.4, alt)
    if fuga:
        alt = mat('MULTIPLY_ADD', fuga, -1.0, alt)

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.3; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', rough, 0)
    if vernice:                  # legno dipinto: la vernice copre, salta lungo la fibra e sugli spigoli consumati
        scrost = soglia(rumore(vec('MULTIPLY', pos, (0.5, 5.0, 1.0)), 3, 8, 0.7), 0.4, 0.42)
        if spigoli: scrost = mat('MULTIPLY', scrost, mat('SUBTRACT', 1.0, spigoli))
        colore = misto(colore, misto(lin(VERNICI[vernice]), lin(tuple(c * 0.85 for c in VERNICI[vernice])), fibra), scrost)
        ruvido = mat('ADD', 0.5, 0)
    if taglio == 'doghe':        # i cerchi di ferro della botte: fasce scure lungo il giro, vicine ai bordi e al centro
        h = mat('ABSOLUTE', V)
        cerchi = mat('MAXIMUM', mat('MULTIPLY', mat('GREATER_THAN', h, 0.26), mat('LESS_THAN', h, 0.31)),
                     mat('MULTIPLY', mat('GREATER_THAN', h, 0.42), mat('LESS_THAN', h, 0.47)))
        colore = misto(colore, misto(lin((54, 52, 50)), lin((92, 60, 40)), soglia(rumore(pos, 8, 3), 0.55, 0.8)), cerchi)
        alt = mat('MULTIPLY_ADD', cerchi, 0.5, alt)
    if spigoli:
        colore = misto(colore, lin(tuple(min(255, c + 45) for c in chiaro)), mat('MULTIPLY', spigoli, 0.75))
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', spigoli, 0.85))
    if crepe:
        colore = misto(colore, (0.012, 0.009, 0.006, 1), crepe)
    if schegge:
        colore = misto(colore, lin((206, 170, 120)), schegge)
    if carbone:
        nero = misto((0.04, 0.038, 0.036, 1), (0.012, 0.011, 0.01, 1), scaglie)
        colore = misto(colore, nero, carbone)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', carbone, 0.95))
        strinato = mat('SUBTRACT', soglia(fuoco, 0.42, 0.48), soglia(fuoco, 0.52, 0.56))
        colore = misto(colore, lin((72, 36, 16)), mat('MULTIPLY', strinato, 0.7))
    if fuga:
        colore = misto(colore, (0.012, 0.009, 0.006, 1), fuga)
    chiudi(n, L, colore, ruvido, alt)
    return m
