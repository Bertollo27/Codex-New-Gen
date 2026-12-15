# RICETTA «terreni» della libreria dei materiali (scheda materiali/terreni/scheda.json, Nico 15/12/2026): il suolo
# all'aperto e i pavimenti di terra. Procedurale. Una combinazione = SUOLO × RILIEVO (integro, consumato = calpestato,
# rotto = solchi e buche, bruciato = cenere) × UMIDITÀ (asciutto, bagnato = pozzanghere) × COPERTURA (nessuna, foglie
# cadute, neve leggera: strati sopra). Coordinate del mondo: il suolo continua da una forma all'altra.
from nodi import chiudi, coordinate, lin, materiale

SUOLI = {  # (scuro, chiaro) in sRGB 0-255, ruvidezza
    'terra battuta': ((88, 66, 44), (150, 118, 82), 0.85), 'fango': ((46, 34, 22), (98, 76, 50), 0.45),
    'sabbia': ((170, 144, 100), (228, 208, 160), 0.9), 'ghiaia': ((92, 88, 82), (176, 170, 158), 0.8),
    'erba': ((44, 70, 26), (120, 150, 58), 0.8), 'erba secca': ((112, 96, 50), (200, 180, 108), 0.85),
    'sottobosco con foglie': ((40, 30, 20), (96, 72, 44), 0.8), 'neve': ((150, 164, 186), (232, 238, 246), 0.6),
}
STRATI_RILIEVO = {'integro': [], 'consumato': ['calpestato'], 'rotto': ['solchi', 'buche'], 'bruciato': ['cenere']}

def crea(nome, valori, seme=0):
    suolo, rilievo, umidita, copertura = valori['suolo'], valori['rilievo'], valori['umidita'], valori['copertura']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 7.3, seme * 3.1, 0))
    scuro, chiaro, ruv = SUOLI[suolo]

    # ---- il SUOLO: grana, zolle e quello che lo fa riconoscere ----
    zolle = rumore(pos, 0.8, 4)
    grana = rumore(pos, 40, 6, 0.7)
    alt = mat('MULTIPLY_ADD', zolle, 0.5, mat('MULTIPLY', grana, 0.25))
    tono = mat('MULTIPLY_ADD', zolle, 0.7, mat('MULTIPLY', grana, 0.3))
    ciuffi = sassi = foglie = None
    if suolo == 'terra battuta':      # sassolini sparsi nella terra pressata
        sv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, sv.inputs['Vector']); sv.inputs['Scale'].default_value = 5
        sassi = mat('MULTIPLY', mat('LESS_THAN', sv.outputs['Distance'], 0.2), mat('GREATER_THAN', mat('ADD', sv.outputs['Color'], 0), 0.7))
        tono = mat('MULTIPLY_ADD', soglia(rumore(pos, 2, 4), 0.5, 0.65), -0.35, tono)    # chiazze più scure di terra smossa
        alt = mat('MULTIPLY_ADD', sassi, 0.3, alt)
    elif suolo == 'fango':            # solchi molli e lucidi
        alt = mat('MULTIPLY_ADD', rumore(pos, 3, 3), 0.6, alt)
        tono = mat('MULTIPLY_ADD', soglia(rumore(pos, 3, 3), 0.35, 0.65), 0.7, mat('MULTIPLY', tono, 0.3))
    elif suolo == 'sabbia':           # increspature del vento
        on = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y'); L(pos, on.inputs['Vector'])
        for k, v in {'Scale': 6, 'Distortion': 6, 'Detail': 2, 'Detail Scale': 0.6}.items(): on.inputs[k].default_value = v
        alt = mat('MULTIPLY_ADD', on.outputs['Fac'], 0.5, mat('MULTIPLY', grana, 0.1))
        tono = mat('MULTIPLY_ADD', on.outputs['Fac'], 0.3, tono)
    elif suolo == 'ghiaia':           # ciottoli tondi con fughe scure
        gv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, gv.inputs['Vector']); gv.inputs['Scale'].default_value = 16
        ge = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, ge.inputs['Vector']); ge.inputs['Scale'].default_value = 16
        sassi = soglia(ge.outputs['Distance'], 0.02, 0.14)
        alt = mat('MULTIPLY_ADD', sassi, 0.9, mat('MULTIPLY', grana, 0.1))
        tono = mat('MULTIPLY_ADD', mat('ADD', gv.outputs['Color'], 0), 0.6, mat('MULTIPLY', sassi, 0.4))
    elif suolo in ('erba', 'erba secca'):   # fili fitti e ciuffi più alti
        fili = rumore(pos, 35, 4, 0.8)
        ciuffi = soglia(rumore(pos, 6, 5, 0.6), 0.45, 0.65)
        alt = mat('MULTIPLY_ADD', fili, 0.5, mat('MULTIPLY_ADD', ciuffi, 0.6, mat('MULTIPLY', zolle, 0.2)))
        tono = mat('MULTIPLY_ADD', fili, 0.45, mat('MULTIPLY_ADD', ciuffi, 0.35, mat('MULTIPLY', zolle, 0.3)))
    elif suolo == 'sottobosco con foglie':  # foglie secche fitte, rametti
        fv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, fv.inputs['Vector']); fv.inputs['Scale'].default_value = 10
        foglie = mat('LESS_THAN', mat('MULTIPLY_ADD', rumore(pos, 40, 2), 0.3, fv.outputs['Distance']), 0.55)
        alt = mat('MULTIPLY_ADD', foglie, 0.4, alt)
    elif suolo == 'neve':             # cumuli morbidi
        alt = mat('MULTIPLY_ADD', rumore(pos, 1.5, 3), 0.6, mat('MULTIPLY', grana, 0.05))
        tono = mat('MULTIPLY_ADD', rumore(pos, 1.5, 3), 1.0, -0.1)

    # ---- RILIEVO ----
    calp = solchi = buche = cenere = None
    if 'calpestato' in strati:   # passaggi: la superficie si spiana e schiarisce, l'erba si consuma fino alla terra
        calp = soglia(rumore(pos, 0.6, 3), 0.42, 0.6)
        alt = mat('MULTIPLY', alt, mat('SUBTRACT', 1.0, mat('MULTIPLY', calp, 0.3)))
    if 'solchi' in strati:       # rotto: solchi di ruote paralleli lungo v
        so = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); L(pos, so.inputs['Vector'])
        for k, v in {'Scale': 0.2, 'Distortion': 1.0, 'Detail': 2, 'Detail Scale': 0.5}.items(): so.inputs[k].default_value = v
        solchi = soglia(so.outputs['Fac'], 0.82, 0.95)
        alt = mat('MULTIPLY_ADD', solchi, -1.2, alt)
    if 'buche' in strati:        # rotto: buche e smottamenti
        buche = soglia(rumore(pos, 1.3, 4), 0.62, 0.7)
        alt = mat('MULTIPLY_ADD', buche, -1.4, alt)
    if 'cenere' in strati:       # bruciato: chiazze nere e cenere grigia
        cenere = soglia(rumore(pos, 0.9, 4, 0.5), 0.38, 0.52)
        alt = mat('MULTIPLY_ADD', cenere, -0.08, alt)

    # ---- PITTURA ----
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.2; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.85; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', ruv, 0)
    if sassi is not None and suolo == 'terra battuta':
        colore = misto(colore, lin((168, 160, 146)), sassi)
    if suolo == 'ghiaia':
        colore = misto(lin((40, 36, 32)), colore, sassi)
    if ciuffi is not None:      # i ciuffi alti prendono più luce sulle punte
        colore = misto(colore, lin(tuple(min(255, c + 30) for c in chiaro)), mat('MULTIPLY', ciuffi, 0.4))
    if foglie is not None:      # foglie arancio, rosse e brune
        tf = n('ShaderNodeValToRGB'); tf.color_ramp.elements[0].color = lin((120, 54, 22)); tf.color_ramp.elements[1].color = lin((196, 132, 44))
        L(rumore(pos, 9, 2), tf.inputs[0]); colore = misto(colore, tf.outputs[0], foglie)
    if calp is not None:
        terra = lin((130, 102, 70)) if suolo in ('erba', 'erba secca', 'sottobosco con foglie') else lin(tuple(min(255, c + 20) for c in chiaro))
        colore = misto(colore, terra, mat('MULTIPLY', calp, 0.75))
    if solchi is not None:
        colore = misto(colore, lin((52, 40, 28)), solchi)
    if buche is not None:
        colore = misto(colore, lin((36, 28, 20)), buche)
    if cenere is not None:
        colore = misto(misto(colore, lin((20, 18, 16)), cenere), lin((122, 118, 112)), mat('MULTIPLY', soglia(rumore(pos, 7, 3), 0.55, 0.65), cenere))
    if umidita == 'bagnato':    # pozzanghere negli avvallamenti: scure, piatte e lucide
        pozza = mat('SUBTRACT', 1.0, soglia(rumore(pos, 1.2, 3), 0.4, 0.44))
        colore = misto(misto(colore, (0.0, 0.0, 0.0, 1), 0.3), lin((70, 84, 96)), mat('MULTIPLY', pozza, 0.9))
        ruvido = mat('MULTIPLY_ADD', pozza, -0.36, 0.4)
        alt = mat('MULTIPLY', alt, mat('SUBTRACT', 1.0, mat('MULTIPLY', pozza, 0.8)))
    if copertura == 'foglie cadute':   # foglie sparse sopra il suolo
        cv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, cv.inputs['Vector']); cv.inputs['Scale'].default_value = 8
        sopra = mat('MULTIPLY', mat('LESS_THAN', cv.outputs['Distance'], 0.45), mat('GREATER_THAN', mat('ADD', cv.outputs['Color'], 0), 0.3))
        tf = n('ShaderNodeValToRGB'); tf.color_ramp.elements[0].color = lin((130, 60, 24)); tf.color_ramp.elements[1].color = lin((206, 150, 50))
        L(mat('ADD', cv.outputs['Color'], 0), tf.inputs[0]); colore = misto(colore, tf.outputs[0], sopra)
        alt = mat('MULTIPLY_ADD', sopra, 0.25, alt)
    elif copertura == 'neve leggera':  # velo bianco che lascia vedere le punte del suolo
        velo = soglia(mat('SUBTRACT', rumore(pos, 1.2, 3), mat('MULTIPLY', alt, 0.15)), 0.3, 0.45)
        colore = misto(colore, lin((220, 228, 240)), mat('MULTIPLY', velo, 0.9))
        alt = mat('MULTIPLY', alt, mat('SUBTRACT', 1.0, mat('MULTIPLY', velo, 0.2)))
    chiudi(n, L, colore, ruvido, alt, 0.5, 0.02)
    return m
