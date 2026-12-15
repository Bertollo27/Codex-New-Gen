# RICETTA «pietra» della libreria dei materiali (scheda materiali/pietra/scheda.json, Nico 15/12/2026): procedurale,
# nessuna immagine di partenza. Una combinazione = POSA (lastre, opera incerta, ciottoli, conci) × RILIEVO (integro,
# consumato, rotto, bruciato) × TINTA × MUSCHIO × LAVORAZIONE. Metri veri sulla faccia: vale per pavimenti e muri.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'grigia': ((96, 94, 90), (168, 164, 156)), 'chiara': ((170, 160, 138), (226, 218, 198)),
    'rossiccia': ((130, 82, 58), (196, 142, 104)), 'scura': ((46, 46, 48), (98, 98, 102)),
    'marmo bianco': ((172, 168, 162), (232, 228, 220)), 'marmo verde': ((34, 66, 52), (104, 146, 116)),
    'ardesia': ((38, 44, 52), (96, 104, 114)),
}
VENE = {'marmo bianco': (118, 112, 108), 'marmo verde': (222, 232, 220)}   # il colore delle vene del marmo
FUGA = (58, 52, 44)                  # la malta e la terra tra le pietre
LAVORAZIONE = {'rozza': (0.92, 1.0), 'squadrata': (0.8, 0.6), 'levigata': (0.35, 0.25)}   # ruvidezza, forza della grana
# gli strati di ogni rilievo (grana, fughe e differenze valgono per tutti)
STRATI_RILIEVO = {'integro': [], 'consumato': ['smussate'], 'rotto': ['crepe', 'mancanti'], 'bruciato': ['fuliggine', 'crepe', 'sfoglie']}

def crea(nome, valori, seme=0):
    posa, rilievo, tinta, lav = valori['posa'], valori['rilievo'], valori['tinta'], valori['lavorazione']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    ruv, forza = LAVORAZIONE[lav]
    sposta = vec('ADD', pos, (seme * 7.3, seme * 3.1, 0))   # le versioni A/B/C: stessa posa, pietre diverse
    # le fughe non sono righe da squadra: un poco di storto, in metri
    storto = n('ShaderNodeTexNoise'); L(sposta, storto.inputs['Vector']); storto.inputs['Scale'].default_value = 3; storto.inputs['Detail'].default_value = 3
    somma = n('ShaderNodeVectorMath', operation='ADD'); L(sposta, somma.inputs[0])
    L(vec('MULTIPLY', vec('SUBTRACT', storto.outputs['Color'], (0.5, 0.5, 0.5)), (0.04, 0.04, 0)), somma.inputs[1]); sposta = somma.outputs[0]

    # ---- la POSA: dove stanno le pietre (caso = un numero per pietra, bordo = 0 nella fuga, 1 dentro) ----
    if posa in ('lastre', 'conci'):
        largo, alto, fuga = (0.6, 0.4, 0.012) if posa == 'lastre' else (0.5, 0.28, 0.015)
        b = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=0.8 if posa == 'lastre' else 1.0, squash_frequency=2)
        L(sposta, b.inputs['Vector'])
        for k, v in {'Scale': 1.0, 'Mortar Size': fuga, 'Mortar Smooth': 0.2, 'Bias': 0.0, 'Brick Width': largo, 'Row Height': alto}.items():
            b.inputs[k].default_value = v
        b.inputs['Color1'].default_value = (0, 0, 0, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1); b.inputs['Mortar'].default_value = (0, 0, 0, 1)
        caso = mat('ADD', b.outputs['Color'], 0)
        bordo = mat('SUBTRACT', 1.0, b.outputs['Fac'])
        cupola = mat('ADD', bordo, 0)
    else:
        scala = 2.6 if posa == 'opera incerta' else 9.0
        vo = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(sposta, vo.inputs['Vector']); vo.inputs['Scale'].default_value = scala
        vc = n('ShaderNodeTexVoronoi', feature='F1'); L(sposta, vc.inputs['Vector']); vc.inputs['Scale'].default_value = scala
        caso = mat('ADD', vc.outputs['Color'], 0)
        fuga = 0.025 if posa == 'opera incerta' else 0.09
        bordo = soglia(vo.outputs['Distance'], fuga * 0.6, fuga)
        # i ciottoli sono tondi: alti in mezzo; le lastre irregolari piatte con lo spigolo appena morbido
        cupola = soglia(vo.outputs['Distance'], fuga * 0.6, 0.45 if posa == 'ciottoli' else fuga * 2)

    # ---- RILIEVO ----
    grana = rumore(pos, 40, 8, 0.7)
    alt = mat('MULTIPLY_ADD', cupola, 0.6, mat('MULTIPLY', grana, 0.3 * forza))
    alt = mat('MULTIPLY_ADD', rumore(pos, 4, 3), 0.1 * forza, alt)              # ogni pietra non è un piano perfetto
    smussate = crepe = mancanti = fuliggine = sfoglie = None
    if 'smussate' in strati:      # consumato: spigoli arrotondati e pietra lisciata dove si passa
        smussate = soglia(rumore(vec('MULTIPLY', pos, (0.5, 1.0, 1.0)), 1.6, 3), 0.42, 0.62)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', mat('SUBTRACT', cupola, 1.0), smussate), 0.3, alt)
        alt = mat('MULTIPLY_ADD', smussate, -0.4, mat('MULTIPLY_ADD', mat('MULTIPLY', grana, smussate), -0.25 * forza, alt))   # la grana se ne va, la pietra si incava
    if 'crepe' in strati:         # rotto e bruciato: crepe dentro le pietre
        cv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (1.0, 1.3, 1.0)), cv.inputs['Vector']); cv.inputs['Scale'].default_value = 5
        crepe = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.0, 0.03)), soglia(rumore(pos, 1.3, 3), 0.45, 0.55))
        alt = mat('MULTIPLY_ADD', crepe, -0.8, alt)
    if 'mancanti' in strati:      # rotto: pietre saltate, sotto la terra
        mancanti = mat('GREATER_THAN', caso, 0.86)
        alt = mat('MULTIPLY_ADD', mancanti, -1.5, alt)
    if 'fuliggine' in strati:     # bruciato: macchie nere di fumo, più forti in basso e nelle fughe
        fuliggine = soglia(mat('MULTIPLY_ADD', rumore(pos, 0.8, 3, 0.5), 0.8, mat('MULTIPLY', mat('SUBTRACT', 1.0, bordo), 0.3)), 0.32, 0.5)
    if 'sfoglie' in strati:       # bruciato: col calore la faccia della pietra si sfoglia a scaglie chiare
        sfoglie = soglia(rumore(sposta, 7, 4, 0.6), 0.58, 0.6)
        alt = mat('MULTIPLY_ADD', sfoglie, -0.5, alt)
    alt = mat('MULTIPLY_ADD', mat('SUBTRACT', 1.0, bordo), -0.6, alt)          # le fughe

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.1; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    tono = mat('MULTIPLY_ADD', mat('SUBTRACT', caso, 0.5), 0.5, mat('MULTIPLY_ADD', grana, 0.5, 0.25))
    tono = mat('MULTIPLY_ADD', rumore(pos, 3, 5), 0.45, tono)
    if tinta == 'ardesia':      # l'ardesia è a fogli: righe fitte e parallele dentro ogni lastra
        fogli = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SIN'); L(sposta, fogli.inputs['Vector'])
        for k, v in {'Scale': 18.0, 'Distortion': 1.5, 'Detail': 3}.items(): fogli.inputs[k].default_value = v
        tono = mat('MULTIPLY_ADD', fogli.outputs['Fac'], 0.25, tono)
        alt = mat('MULTIPLY_ADD', fogli.outputs['Fac'], 0.22, alt)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', ruv, 0)
    if tinta in VENE:           # il marmo: vene sottili e storte che attraversano le lastre
        giro = n('ShaderNodeTexNoise'); L(sposta, giro.inputs['Vector']); giro.inputs['Scale'].default_value = 0.7; giro.inputs['Detail'].default_value = 6
        vv = n('ShaderNodeVectorMath', operation='ADD'); L(sposta, vv.inputs[0]); L(vec('MULTIPLY', giro.outputs['Color'], (2.5, 2.5, 0)), vv.inputs[1])
        vena = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X', wave_profile='SIN'); L(vv.outputs[0], vena.inputs['Vector'])
        for k, v in {'Scale': 0.9, 'Distortion': 4.0, 'Detail': 8, 'Detail Scale': 2.0}.items(): vena.inputs[k].default_value = v
        forza_vena = soglia(rumore(sposta, 0.8, 3), 0.35, 0.65)          # vene più marcate in alcune zone, quasi sparite in altre
        colore = misto(colore, lin(VENE[tinta]), mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(vena.outputs['Fac'], 0.01, 0.05)), forza_vena))
    if smussate:
        colore = misto(colore, lin(chiaro), mat('MULTIPLY', smussate, 0.4))
        ruvido = mat('MINIMUM', ruvido, mat('SUBTRACT', 1.0, mat('MULTIPLY', smussate, 0.45)))
    if crepe:
        colore = misto(colore, (0.015, 0.013, 0.012, 1), crepe)
    if fuliggine:
        colore = misto(colore, (0.02, 0.019, 0.018, 1), mat('MULTIPLY', fuliggine, 0.9))
    if sfoglie:
        colore = misto(colore, lin((176, 160, 136)), mat('MULTIPLY', sfoglie, 0.8))
    colore = misto(lin(FUGA), colore, bordo)
    colore = misto(misto(colore, (0.0, 0.0, 0.0, 1), 0.45), colore, mat('MULTIPLY_ADD', cupola, 0.5, 0.5))   # i bordi delle pietre più scuri
    if valori['muschio'] == 'muschio':   # muschio: nelle fughe e a macchie dove la pietra resta umida
        muschio = mat('MAXIMUM', mat('MULTIPLY', mat('SUBTRACT', 1.0, bordo), soglia(rumore(pos, 1.2, 3), 0.3, 0.45)), soglia(rumore(pos, 2.2, 6, 0.7), 0.5, 0.62))
        colore = misto(colore, misto(lin((52, 74, 30)), lin((96, 120, 52)), rumore(pos, 30, 4)), muschio)
        alt = mat('MULTIPLY_ADD', muschio, 0.15, alt)
    if mancanti:
        colore = misto(colore, misto(lin((64, 50, 36)), lin((96, 78, 56)), rumore(pos, 12, 4)), mancanti)   # la terra dove la pietra manca
    chiudi(n, L, colore, ruvido, alt, 0.5, 0.01)
    return m
