# RICETTA «paglia» della libreria dei materiali (scheda materiali/paglia-e-fieno/scheda.json, Nico 15/12/2026):
# procedurale, nessuna immagine di partenza. Una combinazione = FORMA (tetto di paglia a corsi, fieno sparso) ×
# RILIEVO (integro, consumato, rotto, bruciato) × TINTA × MUSCHIO. Fili lungo v (sui tetti: verso la gronda).
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'dorata': ((140, 104, 48), (226, 192, 116)), 'grigia': ((104, 98, 86), (170, 162, 144)), 'scura': ((66, 52, 32), (124, 100, 62)),
}
CORSO = 0.22                         # metri tra un corso del tetto e quello sotto
STRATI_RILIEVO = {'integro': [], 'consumato': ['diradata'], 'rotto': ['diradata', 'buchi'], 'bruciato': ['carbone', 'buchi']}

def crea(nome, valori, seme=0):
    forma, rilievo, tinta = valori['forma'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 5.7, seme * 2.3, 0))

    # ---- la FORMA: i fili (fibra 0-1) e l'altezza di base ----
    if forma == 'tetto di paglia':
        # fili lunghi lungo v, corsi sovrapposti: ogni corso sale dalla gronda e finisce con un orlo d'ombra
        fibra = rumore(vec('MULTIPLY', pos, (1.0, 0.04, 1.0)), 90, 4, 0.5)
        sfrangia = mat('MULTIPLY', rumore(vec('MULTIPLY', pos, (1.0, 0.1, 1.0)), 40, 2), 0.06)
        corso = mat('FRACT', mat('DIVIDE', mat('ADD', V, sfrangia), CORSO))
        alt = mat('MULTIPLY_ADD', corso, 0.8, mat('MULTIPLY', fibra, 0.35))
        ombra = soglia(corso, 0.0, 0.25)                                   # 0 sotto l'orlo del corso di sopra
    else:
        # fieno sparso: a ciuffi di circa 40 cm, ognuno coi fili in un verso suo (preso dal caso del ciuffo)
        ciuffo = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, ciuffo.inputs['Vector']); ciuffo.inputs['Scale'].default_value = 2.5
        giro = n('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); L(pos, giro.inputs['Vector'])
        L(mat('MULTIPLY', ciuffo.outputs['Color'], 3.14), giro.inputs['Angle'])
        fibra = soglia(rumore(vec('MULTIPLY', giro.outputs[0], (1.0, 0.05, 1.0)), 30, 3, 0.5), 0.35, 0.7)
        mucchi = rumore(pos, 1.5, 4)
        alt = mat('MULTIPLY_ADD', mucchi, 1.0, mat('MULTIPLY', fibra, 0.4))
        ombra = soglia(mucchi, 0.25, 0.6)
    diradata = buchi = carbone = None
    if 'diradata' in strati:     # consumato e rotto: la paglia si dirada e lascia vedere il fondo scuro
        diradata = soglia(rumore(pos, 1.8, 5), 0.5, 0.62)
        alt = mat('MULTIPLY_ADD', diradata, -0.4, alt)
    if 'buchi' in strati:        # rotto e bruciato: buchi veri, sotto il buio (o la terra)
        buchi = soglia(rumore(vec('MULTIPLY', pos, (1.0, 0.6, 1.0)), 1.4, 4, 0.7), 0.62, 0.65)
        alt = mat('MULTIPLY_ADD', buchi, -2.0, alt)
    if 'carbone' in strati:      # bruciato: la paglia annerita attorno ai buchi
        carbone = soglia(rumore(vec('MULTIPLY', pos, (1.0, 0.6, 1.0)), 1.4, 4, 0.7), 0.48, 0.6)
        alt = mat('MULTIPLY_ADD', carbone, -0.6, alt)                      # la paglia bruciata si affloscia

    # ---- PITTURA ----
    scuro, chiaro = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.2; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.85; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(mat('MULTIPLY_ADD', rumore(vec('MULTIPLY', pos, (2.0, 0.3, 1.0)), 3, 3), 0.45, mat('MULTIPLY', fibra, 0.7)), rampa.inputs[0])
    colore = misto(misto(lin(scuro), (0.03, 0.025, 0.015, 1), 0.6), rampa.outputs[0], mat('ADD', mat('MULTIPLY', ombra, 0.75), 0.25))
    ruvido = mat('ADD', 0.95, 0)
    if diradata:
        colore = misto(colore, (0.035, 0.028, 0.018, 1), mat('MULTIPLY', diradata, 0.85))
    if carbone:
        colore = misto(colore, misto((0.02, 0.018, 0.016, 1), lin((90, 52, 24)), soglia(rumore(pos, 8, 3), 0.55, 0.7)), carbone)
    if valori['muschio'] == 'muschio':   # muschio: sui tetti vecchi, a cuscinetti verdi negli orli dei corsi
        muschio = mat('MULTIPLY', soglia(rumore(pos, 2.0, 6, 0.7), 0.45, 0.56), mat('SUBTRACT', 1.0, mat('MULTIPLY', ombra, 0.5)))
        colore = misto(colore, misto(lin((54, 72, 30)), lin((104, 122, 56)), rumore(pos, 25, 4)), muschio)
        alt = mat('MULTIPLY_ADD', muschio, 0.3, alt)
    if buchi:
        colore = misto(colore, (0.006, 0.005, 0.004, 1), buchi)
    chiudi(n, L, colore, ruvido, alt, 0.7, 0.012)
    return m
