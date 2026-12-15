# RICETTA «vetro» della libreria dei materiali (scheda materiali/vetro/scheda.json, Nico 15/12/2026): vetro di finestre,
# bottiglie e lanterne, vetrate piombate, cristallo. Procedurale. Una combinazione = VETRO (chiaro, verdastro, piombato,
# cristallo, vetrata a colori) × RILIEVO (integro, consumato = opaco e graffiato, rotto = crepe e buchi, bruciato =
# affumicato). Dall'alto il vetro si legge dal riflesso e dal colore, non dalla trasparenza.
from nodi import chiudi, coordinate, lin, materiale

VETRI = {  # (fondo, riflesso) in sRGB 0-255, ruvidezza
    'chiaro': ((120, 150, 156), (214, 232, 236), 0.05), 'verdastro': ((70, 104, 78), (168, 200, 160), 0.08),
    'piombato': ((112, 140, 146), (206, 224, 226), 0.06), 'cristallo': ((120, 150, 182), (240, 246, 252), 0.02),
    'vetrata a colori': ((112, 140, 146), (206, 224, 226), 0.06),
}
VETRATA = [(150, 40, 40), (40, 70, 140), (200, 160, 50), (50, 110, 60), (110, 50, 120)]
STRATI_RILIEVO = {'integro': [], 'consumato': ['opaco'], 'rotto': ['crepe', 'buchi'], 'bruciato': ['fumo']}

def crea(nome, valori, seme=0):
    vetro, rilievo = valori['vetro'], valori['rilievo']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 2.9, seme * 5.1, 0))
    fondo, rifl, ruv = VETRI[vetro]

    # ---- il VETRO: riflesso a fasce oblique, onde lente del vetro soffiato ----
    fascia = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL'); L(pos, fascia.inputs['Vector'])
    for k, v in {'Scale': 0.35, 'Distortion': 1.0, 'Detail': 1, 'Detail Scale': 0.5}.items(): fascia.inputs[k].default_value = v
    soffiato = rumore(pos, 4, 2)
    alt = mat('MULTIPLY', soffiato, 0.3)
    tono = mat('MULTIPLY_ADD', soglia(fascia.outputs['Fac'], 0.6, 0.9), 0.6, mat('MULTIPLY', soffiato, 0.4))
    piombo = None
    if vetro in ('piombato', 'vetrata a colori'):   # losanghe di 15 cm legate da listelli di piombo
        a, b = mat('DIVIDE', mat('ADD', U, V), 0.15), mat('DIVIDE', mat('SUBTRACT', U, V), 0.15)
        lista = lambda t: mat('GREATER_THAN', mat('ABSOLUTE', mat('SUBTRACT', mat('FRACT', t), 0.5)), 0.44)
        piombo = mat('MAXIMUM', lista(a), lista(b))
        alt = mat('MULTIPLY_ADD', piombo, 0.8, alt)
        losanga = n('ShaderNodeCombineXYZ'); L(mat('FLOOR', a), losanga.inputs[0]); L(mat('FLOOR', b), losanga.inputs[1])
    elif vetro == 'cristallo':      # faccette tagliate che riflettono a scatti
        fv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, fv.inputs['Vector']); fv.inputs['Scale'].default_value = 9
        tono = mat('MULTIPLY_ADD', mat('ADD', fv.outputs['Color'], 0), 0.6, mat('MULTIPLY', tono, 0.5))
        alt = mat('MULTIPLY_ADD', mat('ADD', fv.outputs['Color'], 0), 0.6, alt)

    # ---- RILIEVO ----
    opaco = crepe = buchi = fumo = None
    if 'opaco' in strati:     # consumato: velo opaco e graffi sottili
        opaco = soglia(rumore(pos, 2, 4), 0.42, 0.6)
        graffi = soglia(rumore(vec('MULTIPLY', pos, (1.0, 12.0, 1.0)), 6, 2), 0.62, 0.66)
        alt = mat('MULTIPLY_ADD', graffi, 0.3, alt)
        opaco = mat('MAXIMUM', opaco, graffi)
    if 'crepe' in strati:     # rotto: crepe a raggiera
        cv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, cv.inputs['Vector']); cv.inputs['Scale'].default_value = 3
        crepe = mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.0, 0.025))
        alt = mat('MULTIPLY_ADD', crepe, 0.8, alt)
    if 'buchi' in strati:     # rotto: pezzi mancanti, buio dietro
        buchi = soglia(rumore(pos, 1.5, 3), 0.6, 0.62)
        alt = mat('MULTIPLY_ADD', buchi, -1.0, alt)
    if 'fumo' in strati:      # bruciato: affumicato a chiazze
        fumo = soglia(rumore(pos, 1.2, 4, 0.5), 0.35, 0.6)

    # ---- PITTURA ----
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.1; rampa.color_ramp.elements[0].color = lin(fondo)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(rifl)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', ruv, 0)
    if vetro == 'vetrata a colori':  # ogni losanga del suo colore, il riflesso resta sopra
        caso = n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); L(losanga.outputs[0], caso.inputs['Vector'])
        tc = n('ShaderNodeValToRGB'); r = tc.color_ramp; r.interpolation = 'CONSTANT'
        r.elements[0].color = lin(VETRATA[0]); r.elements[1].position = 0.2; r.elements[1].color = lin(VETRATA[1])
        for i, c in enumerate(VETRATA[2:], 2):
            e = r.elements.new(i * 0.2); e.color = lin(c)
        L(caso.outputs['Value'], tc.inputs[0])
        colore = misto(tc.outputs[0], colore, mat('MULTIPLY', tono, 0.5))
    if piombo is not None:
        colore = misto(colore, lin((54, 56, 60)), piombo)
        ruvido = mat('MULTIPLY_ADD', piombo, 0.5, ruvido)
    if opaco is not None:
        colore = misto(colore, lin((196, 204, 206)), mat('MULTIPLY', opaco, 0.6))
        ruvido = mat('MULTIPLY_ADD', opaco, 0.5, ruvido)
    if crepe is not None:
        colore = misto(colore, lin((240, 246, 248)), crepe)
    if buchi is not None:
        colore = misto(colore, lin((12, 14, 16)), buchi)
    if fumo is not None:
        colore = misto(colore, lin((40, 36, 32)), mat('MULTIPLY', fumo, 0.85))
        ruvido = mat('MULTIPLY_ADD', fumo, 0.5, ruvido)
    chiudi(n, L, colore, ruvido, alt, 0.3, 0.005)
    return m
