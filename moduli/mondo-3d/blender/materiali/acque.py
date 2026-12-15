# RICETTA «acque» della libreria dei materiali (scheda materiali/acque/scheda.json, Nico 15/12/2026): mare, fiumi, laghi,
# paludi e ghiaccio. Procedurale. Una combinazione = ACQUA (limpida, palude, mare, ghiaccio) × RILIEVO (calma,
# increspata, mossa, rotta = ghiaccio spaccato) × COPERTURA (nessuna, alghe e ninfee, schiuma, neve sul ghiaccio).
# Coordinate del mondo; le onde corrono lungo il nord.
from nodi import chiudi, coordinate, lin, materiale

ACQUE = {  # (fondo, superficie) in sRGB 0-255, ruvidezza
    'limpida': ((40, 92, 104), (96, 156, 160), 0.05), 'palude': ((40, 48, 26), (92, 96, 52), 0.15),
    'mare': ((22, 58, 92), (64, 116, 150), 0.08), 'ghiaccio': ((150, 186, 204), (214, 232, 240), 0.25),
}
STRATI_RILIEVO = {'calma': [], 'increspata': ['increspature'], 'mossa': ['onde', 'creste'], 'rotta': ['spaccature']}

def crea(nome, valori, seme=0):
    acqua, rilievo, copertura = valori['acqua'], valori['rilievo'], valori['copertura']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 5.3, seme * 8.9, 0))
    fondo, sup, ruv = ACQUE[acqua]

    # ---- l'ACQUA: fondali più scuri e più chiari, riflessi lenti ----
    fondali = rumore(pos, 0.4, 3)
    alt = mat('MULTIPLY', rumore(pos, 2, 3), 0.3)
    tono = mat('MULTIPLY_ADD', fondali, 0.8, mat('MULTIPLY', rumore(pos, 6, 3), 0.2))
    if acqua == 'palude':       # acqua ferma e torbida, macchie di fango
        tono = mat('MULTIPLY_ADD', soglia(rumore(pos, 1.5, 4), 0.45, 0.6), 0.5, mat('MULTIPLY', tono, 0.6))
    elif acqua == 'ghiaccio':   # bolle e venature bianche nel ghiaccio
        vg = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, vg.inputs['Vector']); vg.inputs['Scale'].default_value = 1.5
        tono = mat('MULTIPLY_ADD', mat('SUBTRACT', 1.0, soglia(vg.outputs['Distance'], 0.0, 0.02)), 0.2, mat('MULTIPLY', tono, 0.7))

    # ---- RILIEVO ----
    creste = spacc = None
    if 'increspature' in strati:   # vento leggero: righe fitte e spezzate
        ic = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y'); L(pos, ic.inputs['Vector'])
        for k, v in {'Scale': 4, 'Distortion': 8, 'Detail': 3, 'Detail Scale': 1.5}.items(): ic.inputs[k].default_value = v
        alt = mat('MULTIPLY_ADD', ic.outputs['Fac'], 0.5, alt)
        tono = mat('MULTIPLY_ADD', ic.outputs['Fac'], 0.5, tono)
    if 'onde' in strati:           # onde lunghe con il lato in ombra
        on = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SAW'); L(pos, on.inputs['Vector'])
        for k, v in {'Scale': 0.8, 'Distortion': 4, 'Detail': 4, 'Detail Scale': 1.0}.items(): on.inputs[k].default_value = v
        alt = mat('MULTIPLY_ADD', on.outputs['Fac'], 1.6, alt)
        tono = mat('MULTIPLY_ADD', on.outputs['Fac'], 0.5, tono)
        if 'creste' in strati:
            creste = mat('MULTIPLY', soglia(on.outputs['Fac'], 0.85, 0.95), soglia(rumore(pos, 3, 4), 0.4, 0.55))
    if 'spaccature' in strati:     # ghiaccio rotto: lastre separate da acqua scura
        sv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, sv.inputs['Vector']); sv.inputs['Scale'].default_value = 0.9
        spacc = mat('SUBTRACT', 1.0, soglia(sv.outputs['Distance'], 0.0, 0.04))
        alt = mat('MULTIPLY_ADD', spacc, -1.5, alt)

    # ---- PITTURA ----
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.2; rampa.color_ramp.elements[0].color = lin(fondo)
    rampa.color_ramp.elements[1].position = 0.85; rampa.color_ramp.elements[1].color = lin(sup)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', ruv, 0)
    if creste is not None:
        colore = misto(colore, lin((226, 236, 238)), creste)
    if spacc is not None:
        colore = misto(colore, lin((20, 44, 60)), spacc)
        ruvido = mat('MULTIPLY_ADD', spacc, -0.2, ruvido)
    if copertura == 'alghe e ninfee':   # tappeti verdi e foglie tonde a galla
        nv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, nv.inputs['Vector']); nv.inputs['Scale'].default_value = 3
        foglia = mat('MULTIPLY', mat('LESS_THAN', nv.outputs['Distance'], 0.35), mat('GREATER_THAN', mat('ADD', nv.outputs['Color'], 0), 0.5))
        alghe = soglia(rumore(pos, 0.9, 4), 0.5, 0.56)
        colore = misto(misto(colore, lin((70, 96, 40)), alghe), lin((84, 128, 52)), foglia)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', mat('MAXIMUM', foglia, alghe), 0.6))
        alt = mat('MULTIPLY_ADD', foglia, 0.3, alt)
    elif copertura == 'schiuma':      # schiuma bianca a filamenti
        sch = soglia(rumore(vec('MULTIPLY', pos, (1.0, 2.5, 1.0)), 2.5, 6, 0.7), 0.5, 0.56)
        colore = misto(colore, lin((222, 230, 230)), mat('MULTIPLY', sch, 0.85))
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', sch, 0.7))
    elif copertura == 'neve':         # neve a chiazze sul ghiaccio
        nv = soglia(rumore(pos, 0.8, 4), 0.48, 0.58)
        colore = misto(colore, lin((236, 240, 246)), nv)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', nv, 0.7))
        alt = mat('MULTIPLY_ADD', nv, 0.1, alt)
    chiudi(n, L, colore, ruvido, alt, 0.4, 0.02)
    return m
