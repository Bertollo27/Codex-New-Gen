# RICETTA «roccia» della libreria dei materiali (scheda materiali/roccia/scheda.json, Nico 15/12/2026): la pietra della
# NATURA (massi, rupi, affioramenti). Procedurale. Una combinazione = FORMA (masso, roccia a strati) × RILIEVO (integro,
# consumato = eroso, rotto = spaccato, bruciato = annerito) × TINTA × COPERTURA (nessuna, muschio, licheni).
# Coordinate del pezzo: gli strati corrono lungo il lato più lungo della roccia.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'grigia': ((84, 84, 82), (164, 160, 152)), 'chiara': ((150, 142, 126), (220, 212, 194)),
    'rossiccia': ((116, 72, 50), (190, 136, 98)), 'scura': ((40, 40, 42), (100, 98, 96)),
}
STRATI_RILIEVO = {'integro': [], 'consumato': ['eroso'], 'rotto': ['spaccature', 'detriti'], 'bruciato': ['fuliggine']}

def crea(nome, valori, seme=0):
    forma, rilievo, tinta, copertura = valori['forma'], valori['rilievo'], valori['tinta'], valori['copertura']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 6.1, seme * 2.7, 0))

    # ---- la FORMA: facce grandi e spigoli, crepe naturali ----
    facce = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, facce.inputs['Vector']); facce.inputs['Scale'].default_value = 1.2
    faccia = mat('ADD', facce.outputs['Color'], 0)
    bordi = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, bordi.inputs['Vector']); bordi.inputs['Scale'].default_value = 1.2
    spigolo = soglia(bordi.outputs['Distance'], 0.0, 0.08)              # 0 sullo spigolo tra due facce
    grana = rumore(pos, 30, 8, 0.7)
    alt = mat('MULTIPLY_ADD', faccia, 0.6, mat('MULTIPLY_ADD', spigolo, 0.4, mat('MULTIPLY', grana, 0.25)))
    tono = mat('MULTIPLY_ADD', mat('SUBTRACT', faccia, 0.5), 0.35, mat('MULTIPLY_ADD', rumore(pos, 3, 6), 0.6, mat('MULTIPLY', grana, 0.3)))
    if forma == 'roccia a strati':      # strati sedimentari lungo u: fasce di spessore diverso, alcune sporgono
        st = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SAW'); L(pos, st.inputs['Vector'])
        for k, v in {'Scale': 2.2, 'Distortion': 2.0, 'Detail': 4, 'Detail Scale': 1.0}.items(): st.inputs[k].default_value = v
        strato = st.outputs['Fac']
        alt = mat('MULTIPLY_ADD', strato, 0.8, alt)
        tono = mat('MULTIPLY_ADD', strato, 0.4, tono)

    # ---- RILIEVO ----
    eroso = spacc = detriti = fuliggine = None
    if 'eroso' in strati:        # consumato: l'acqua e il vento arrotondano gli spigoli e scavano buchi
        eroso = soglia(rumore(pos, 4, 4), 0.45, 0.65)
        alt = mat('MULTIPLY_ADD', eroso, -0.5, mat('MULTIPLY_ADD', spigolo, 0.3, alt))
    if 'spaccature' in strati:   # rotto: spaccature fresche e profonde
        cv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (1.0, 1.4, 1.0)), cv.inputs['Vector']); cv.inputs['Scale'].default_value = 3
        spacc = mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.0, 0.06))
        alt = mat('MULTIPLY_ADD', spacc, -1.5, alt)
    if 'detriti' in strati:      # rotto: schegge chiare dove la roccia si è staccata
        detriti = soglia(rumore(pos, 6, 4, 0.7), 0.58, 0.63)
        alt = mat('MULTIPLY_ADD', detriti, -0.4, alt)
    if 'fuliggine' in strati:    # bruciato: la roccia non brucia, si annerisce di fumo
        fuliggine = soglia(rumore(pos, 0.9, 3, 0.5), 0.38, 0.55)

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.15; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    colore = misto(misto(colore, (0.0, 0.0, 0.0, 1), 0.5), colore, mat('MULTIPLY_ADD', spigolo, 0.6, 0.4))   # gli spigoli in ombra
    ruvido = mat('ADD', 0.9, 0)
    if eroso:
        colore = misto(colore, lin(tuple(min(255, c + 25) for c in chiaro)), mat('MULTIPLY', eroso, 0.7))
        colore = misto(colore, (0.03, 0.03, 0.03, 1), mat('MULTIPLY', soglia(rumore(pos, 4, 4), 0.66, 0.72), 0.8))   # il fondo dei buchi
    if spacc:
        colore = misto(colore, (0.01, 0.01, 0.01, 1), spacc)
    if detriti:
        colore = misto(colore, lin(tuple(min(255, c + 30) for c in chiaro)), detriti)
    if fuliggine:
        colore = misto(colore, (0.018, 0.017, 0.016, 1), mat('MULTIPLY', fuliggine, 0.9))
    if copertura == 'muschio':   # cuscinetti verdi negli incavi e sugli spigoli in ombra
        cop = mat('MAXIMUM', mat('MULTIPLY', mat('SUBTRACT', 1.0, spigolo), 0.8), soglia(rumore(pos, 1.8, 6, 0.7), 0.46, 0.58))
        colore = misto(colore, misto(lin((50, 74, 30)), lin((104, 128, 56)), rumore(pos, 25, 4)), cop)
        alt = mat('MULTIPLY_ADD', cop, 0.2, alt)
    elif copertura == 'licheni':  # macchie tonde piatte, giallo-arancio e grigio-verde
        lv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, lv.inputs['Vector']); lv.inputs['Scale'].default_value = 6
        macchia = mat('MULTIPLY', mat('LESS_THAN', mat('MULTIPLY_ADD', rumore(pos, 20, 3), 0.25, lv.outputs['Distance']), 0.7), mat('GREATER_THAN', mat('ADD', lv.outputs['Color'], 0), 0.25))
        colore = misto(colore, misto(lin((188, 146, 66)), lin((146, 160, 118)), mat('GREATER_THAN', mat('ADD', lv.outputs['Color'], 0), 0.8)), macchia)
    chiudi(n, L, colore, ruvido, alt, 0.6, 0.02)
    return m
