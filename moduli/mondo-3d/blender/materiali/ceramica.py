# RICETTA «ceramica» della libreria dei materiali (scheda materiali/ceramica/scheda.json, Nico 15/12/2026): terracotta,
# maiolica smaltata, cera e osso, per vasi, piatti, candele, ossa e statuette. Procedurale. Una combinazione = MATERIA
# (terracotta, maiolica, cera, osso) × RILIEVO (integro, consumato = scheggiato e sbiadito, rotto = crepe e pezzi
# mancanti, bruciato = annerito; la cera bruciata cola) × TINTA. Coordinate del pezzo: il disegno gira con il vaso.
from nodi import chiudi, coordinate, lin, materiale

MATERIE = {  # (scuro, chiaro) in sRGB 0-255, ruvidezza
    'terracotta': ((140, 70, 44), (204, 124, 82), 0.85), 'maiolica': ((206, 200, 184), (246, 242, 232), 0.15),
    'cera': ((206, 184, 128), (244, 230, 186), 0.45), 'osso': ((176, 160, 124), (232, 222, 196), 0.6),
}
TINTE = {'naturale': None, 'bianca': (240, 236, 226), 'blu': (44, 76, 140), 'rossa': (156, 44, 36)}
STRATI_RILIEVO = {'integro': [], 'consumato': ['schegge'], 'rotto': ['crepe', 'mancanti'], 'bruciato': ['fuoco']}

def crea(nome, valori, seme=0):
    materia, rilievo, tinta = valori['materia'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 3.3, seme * 7.7, 0))
    scuro, chiaro, ruv = MATERIE[materia]

    # ---- la MATERIA ----
    grana = rumore(pos, 30, 5, 0.6)
    alt = mat('MULTIPLY', grana, 0.2)
    tono = mat('MULTIPLY_ADD', rumore(pos, 2, 3), 0.6, mat('MULTIPLY', grana, 0.3))
    decoro = None
    if materia == 'terracotta':     # i giri del tornio lungo il pezzo
        giri = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y'); L(pos, giri.inputs['Vector'])
        for k, v in {'Scale': 12, 'Distortion': 0.5, 'Detail': 1, 'Detail Scale': 0.5}.items(): giri.inputs[k].default_value = v
        alt = mat('MULTIPLY_ADD', giri.outputs['Fac'], 0.4, alt)
        tono = mat('MULTIPLY_ADD', giri.outputs['Fac'], 0.15, tono)
        decoro = mat('LESS_THAN', mat('ABSOLUTE', mat('SUBTRACT', mat('FRACT', mat('DIVIDE', V, 0.2)), 0.5)), 0.15)   # fasce dipinte
    elif materia == 'maiolica':     # smalto lucido con un decoro a fasce e a foglie
        fasce = mat('LESS_THAN', mat('ABSOLUTE', mat('SUBTRACT', mat('FRACT', mat('DIVIDE', V, 0.12)), 0.5)), 0.08)
        foglie = mat('MULTIPLY', soglia(rumore(vec('MULTIPLY', pos, (1.0, 3.0, 1.0)), 9, 2), 0.58, 0.62), mat('SUBTRACT', 1.0, fasce))
        decoro = mat('MAXIMUM', fasce, foglie)
        alt = mat('MULTIPLY', grana, 0.05)
    elif materia == 'cera':         # colature morbide
        colate = rumore(vec('MULTIPLY', pos, (3.0, 0.6, 1.0)), 5, 3)
        alt = mat('MULTIPLY_ADD', colate, 0.5, alt)
        tono = mat('MULTIPLY_ADD', colate, 0.3, tono)
    elif materia == 'osso':         # pori e venature dell'osso
        pori = soglia(rumore(pos, 60, 3), 0.62, 0.68)
        alt = mat('MULTIPLY_ADD', pori, -0.4, mat('MULTIPLY_ADD', rumore(vec('MULTIPLY', pos, (1.0, 4.0, 1.0)), 8, 4), 0.4, alt))
        tono = mat('MULTIPLY_ADD', pori, -0.3, tono)

    # ---- RILIEVO ----
    schegge = crepe = mancanti = fuoco = None
    if 'schegge' in strati:   # consumato: bordi scheggiati, smalto e colore sbiaditi
        schegge = soglia(rumore(pos, 7, 4, 0.7), 0.54, 0.58)
        alt = mat('MULTIPLY_ADD', schegge, -0.5, alt)
    if 'crepe' in strati:     # rotto: crepe sottili
        cv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, cv.inputs['Vector']); cv.inputs['Scale'].default_value = 4
        crepe = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.0, 0.03)), soglia(rumore(pos, 1.5, 3), 0.38, 0.46))
        alt = mat('MULTIPLY_ADD', crepe, -0.8, alt)
    if 'mancanti' in strati:  # rotto: pezzi staccati, sotto il buio
        mancanti = soglia(rumore(pos, 2, 3), 0.57, 0.59)
        alt = mat('MULTIPLY_ADD', mancanti, -1.4, alt)
    if 'fuoco' in strati:     # bruciato: annerito a chiazze; la cera si scioglie in gocce
        fuoco = soglia(rumore(pos, 1.5, 4, 0.5), 0.4, 0.55)
        if materia == 'cera':
            gocce = soglia(rumore(vec('MULTIPLY', pos, (1.0, 0.3, 1.0)), 6, 3), 0.55, 0.62)
            alt = mat('MULTIPLY_ADD', gocce, 0.8, alt)

    # ---- PITTURA ----
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.2; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.85; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    t = TINTE[tinta]
    if t:   # la tinta: su terracotta e maiolica è il colore del decoro, su cera e osso colora la materia
        colore = misto(colore, lin(t), decoro) if decoro is not None else misto(colore, lin(t), 0.7)
    ruvido = mat('ADD', ruv, 0)
    if schegge is not None:
        colore = misto(misto(colore, lin(chiaro), 0.5), lin(MATERIE['terracotta'][1]) if materia == 'maiolica' else lin(scuro), schegge)
        ruvido = mat('MULTIPLY_ADD', schegge, 0.5, ruvido)
    if crepe is not None:
        colore = misto(colore, lin((30, 24, 20)), crepe)
    if mancanti is not None:
        colore = misto(colore, lin((14, 12, 10)), mancanti)
    if fuoco is not None:
        colore = misto(colore, lin((26, 22, 18)), mat('MULTIPLY', fuoco, 0.85))
        ruvido = mat('MULTIPLY_ADD', fuoco, 0.3, ruvido)
    chiudi(n, L, colore, ruvido, alt, 0.4, 0.004)
    return m
