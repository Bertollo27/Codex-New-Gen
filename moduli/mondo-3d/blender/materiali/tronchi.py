# RICETTA «tronchi» della libreria dei materiali (scheda materiali/travi-e-tronchi/scheda.json, Nico 15/12/2026): il legno
# GREZZO del costruito e della natura. Procedurale. Una combinazione = FORMA (trave squadrata con l'ascia, palo tondo
# scortecciato, tronco con la corteccia) × RILIEVO × TINTA × MUSCHIO. La fibra corre lungo u: sugli oggetti u segue il
# lato più lungo (nodi.coordinate), quindi lungo la trave e su per il tronco.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255; la corteccia ha i suoi toni, più freddi
    'chiara': ((150, 116, 78), (214, 180, 134)), 'scura': ((58, 38, 24), (118, 82, 52)), 'grigia': ((88, 84, 78), (158, 150, 138)),
}
CORTECCE = {'chiara': ((70, 62, 52), (150, 136, 116)), 'scura': ((34, 28, 22), (96, 82, 66)), 'grigia': ((70, 70, 68), (150, 148, 142))}
STRATI_RILIEVO = {'integro': [], 'consumato': ['fessure'], 'rotto': ['fessure', 'marcio'], 'bruciato': ['carbone', 'scaglie']}

def crea(nome, valori, seme=0):
    forma, rilievo, tinta = valori['forma'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 4.3, seme * 2.9, 0))

    # ---- la FORMA ----
    fibra = rumore(vec('MULTIPLY', pos, (0.05, 2.5, 1.0)), 30, 5)
    if forma == 'tronco con corteccia':
        # placche di corteccia allungate, solchi profondi tra l'una e l'altra
        pl = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.25, 1.6, 1.0)), pl.inputs['Vector']); pl.inputs['Scale'].default_value = 7
        placca = soglia(pl.outputs['Distance'], 0.0, 0.12)
        alt = mat('MULTIPLY_ADD', placca, 1.0, mat('MULTIPLY', rumore(pos, 25, 4), 0.25))
        tono = mat('MULTIPLY_ADD', placca, 0.6, mat('MULTIPLY', rumore(pos, 6, 4), 0.5))
        scuro, chiaro = CORTECCE[tinta]
        rough = 0.95
    else:
        onda = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SAW'); L(vec('MULTIPLY', pos, (0.1, 1.4, 1.0)), onda.inputs['Vector'])
        for k, v in {'Scale': 4.0, 'Distortion': 3.0, 'Detail': 2, 'Detail Scale': 0.8}.items(): onda.inputs[k].default_value = v
        ven = onda.outputs['Fac']
        tono = mat('MULTIPLY_ADD', ven, 0.55, fibra)
        alt = mat('MULTIPLY', mat('ADD', ven, fibra), 0.06)
        if forma == 'trave squadrata':
            # i colpi d'ascia: faccette lunghe una spanna, ognuna inclinata a caso
            ascia = n('ShaderNodeTexVoronoi', feature='F1'); L(vec('MULTIPLY', pos, (0.6, 2.2, 1.0)), ascia.inputs['Vector']); ascia.inputs['Scale'].default_value = 5
            faccia = mat('ADD', ascia.outputs['Color'], 0)
            alt = mat('MULTIPLY_ADD', faccia, 0.5, alt)
            tono = mat('MULTIPLY_ADD', mat('SUBTRACT', faccia, 0.5), 0.35, tono)
            nodi_ = soglia(rumore(pos, 3.5, 2), 0.78, 0.82)     # nodi scuri sparsi
            tono = mat('MULTIPLY_ADD', nodi_, -0.6, tono)
        scuro, chiaro = TINTE[tinta]
        rough = 0.8

    # ---- RILIEVO ----
    fessure = marcio = carbone = scaglie = None
    if 'fessure' in strati:      # consumato: le fessure della stagionatura lungo la fibra, la superficie ingrigisce
        fv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.08, 2.0, 1.0)), fv.inputs['Vector']); fv.inputs['Scale'].default_value = 4
        fessure = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(fv.outputs['Distance'], 0.0, 0.05)), soglia(rumore(pos, 1.5, 3), 0.38, 0.46))
        alt = mat('MULTIPLY_ADD', fessure, -1.2, alt)
    if 'marcio' in strati:       # rotto: il legno marcio si sfalda a fibre, scuro e molle; pezzi mancanti
        marcio = soglia(rumore(pos, 1.6, 6, 0.7), 0.5, 0.58)
        alt = mat('MULTIPLY_ADD', marcio, -0.9, mat('MULTIPLY_ADD', mat('MULTIPLY', marcio, fibra), 0.6, alt))
    if 'carbone' in strati:
        fuoco = rumore(pos, 1.4, 3, 0.5)
        carbone = soglia(fuoco, 0.46, 0.54)
        sv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.5, 1.4, 1.0)), sv.inputs['Vector']); sv.inputs['Scale'].default_value = 10
        scaglie = soglia(sv.outputs['Distance'], 0.0, 0.06)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', mat('SUBTRACT', scaglie, 1.0), carbone), 1.4, alt)

    # ---- PITTURA ----
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.25; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', rough, 0)
    if fessure:
        colore = misto(colore, lin(CORTECCE['grigia'][1] if forma != 'tronco con corteccia' else CORTECCE['grigia'][0]), 0.35)
        colore = misto(colore, (0.012, 0.009, 0.006, 1), fessure)
    if marcio:
        colore = misto(colore, misto(lin((52, 40, 28)), lin((96, 80, 56)), fibra), marcio)
    if carbone:
        colore = misto(colore, misto((0.04, 0.038, 0.036, 1), (0.012, 0.011, 0.01, 1), scaglie), carbone)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', carbone, 0.95))
        strinato = mat('SUBTRACT', soglia(fuoco, 0.38, 0.44), soglia(fuoco, 0.48, 0.52))
        colore = misto(colore, lin((72, 36, 16)), mat('MULTIPLY', strinato, 0.7))
    if valori['muschio'] == 'muschio':   # muschio e licheni: a cuscinetti, più fitti in basso (v negativo sui pezzi in piedi)
        muschio = soglia(rumore(pos, 2.5, 6, 0.7), 0.42, 0.54)
        colore = misto(colore, misto(lin((58, 78, 34)), lin((128, 140, 92)), soglia(rumore(pos, 18, 3), 0.4, 0.7)), muschio)
        alt = mat('MULTIPLY_ADD', muschio, 0.3, alt)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', muschio, 0.98))
    chiudi(n, L, colore, ruvido, alt)
    return m
