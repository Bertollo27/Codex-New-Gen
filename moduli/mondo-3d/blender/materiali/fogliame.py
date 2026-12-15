# RICETTA «fogliame» della libreria dei materiali (scheda materiali/fogliame/scheda.json, Nico 15/12/2026): chiome
# degli alberi, cespugli e siepi viste dall'alto. Procedurale. Una combinazione = FOGLIA (latifoglia, aghi) × RILIEVO
# (integro, consumato = rado, rotto = rami spezzati e buchi, bruciato = secco e annerito) × TINTA.
# Coordinate del pezzo: sulla chioma tonda il disegno gira con lei.
from nodi import chiudi, coordinate, lin, materiale

TINTE = {  # (ombra, luce) in sRGB 0-255
    'verde': ((30, 56, 22), (112, 150, 56)), 'scura': ((18, 38, 22), (64, 100, 48)),
    'chiara': ((52, 86, 30), (156, 186, 80)), 'autunnale': ((92, 40, 18), (214, 150, 48)),
}
STRATI_RILIEVO = {'integro': [], 'consumato': ['rado'], 'rotto': ['buchi', 'rami'], 'bruciato': ['secco']}

def crea(nome, valori, seme=0):
    foglia, rilievo, tinta = valori['foglia'], valori['rilievo'], valori['tinta']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 4.3, seme * 6.7, 0))

    # ---- la FOGLIA: ciuffi tondi (latifoglia) o a stella fitta (aghi), con l'ombra fra un ciuffo e l'altro ----
    cv = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, cv.inputs['Vector'])
    cv.inputs['Scale'].default_value = 2.2 if foglia == 'latifoglia' else 3.5
    ciuffo = mat('SUBTRACT', 1.0, soglia(cv.outputs['Distance'], 0.1, 0.75))      # 1 al centro del ciuffo, 0 fra i ciuffi
    if foglia == 'latifoglia':
        foglie = rumore(pos, 14, 5, 0.75)
    else:                       # aghi: fibre sottili che partono dal centro del ciuffo
        foglie = rumore(vec('MULTIPLY', pos, (1.0, 3.0, 1.0)), 45, 3, 0.8)
    alt = mat('MULTIPLY_ADD', ciuffo, 0.9, mat('MULTIPLY', foglie, 0.4))
    tono = mat('MULTIPLY_ADD', ciuffo, 0.65, mat('MULTIPLY_ADD', foglie, 0.35, mat('MULTIPLY', mat('ADD', cv.outputs['Color'], 0), 0.1)))

    # ---- RILIEVO ----
    buchi = rami = secco = None
    vuoto = mat('ADD', 0.0, 0)
    if 'rado' in strati:        # consumato: chioma rada, si vede il buio dentro
        vuoto = mat('MULTIPLY', soglia(rumore(pos, 5, 3), 0.44, 0.5), mat('SUBTRACT', 1.0, ciuffo))
        alt = mat('MULTIPLY_ADD', vuoto, -0.4, alt)
    if 'buchi' in strati:       # rotto: buchi larghi nella chioma
        buchi = soglia(rumore(pos, 1.4, 3), 0.52, 0.56)
        alt = mat('MULTIPLY_ADD', buchi, -1.2, alt)
    if 'rami' in strati:        # rotto: rami spogli che si vedono nei buchi
        rv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(pos, rv.inputs['Vector']); rv.inputs['Scale'].default_value = 3
        rami = mat('MULTIPLY', mat('SUBTRACT', 1.0, soglia(rv.outputs['Distance'], 0.0, 0.03)), buchi)
    if 'secco' in strati:       # bruciato: foglie secche e chiazze nere
        secco = soglia(rumore(pos, 1.0, 4, 0.5), 0.4, 0.55)

    # ---- PITTURA ----
    ombra, luce = TINTE[tinta]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.15; rampa.color_ramp.elements[0].color = lin(ombra)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(luce)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    colore = misto(colore, lin((8, 14, 8)), vuoto)
    if buchi is not None:
        colore = misto(colore, lin((10, 12, 8)), buchi)
        colore = misto(colore, lin((92, 70, 48)), rami)
    if secco is not None:
        colore = misto(misto(colore, lin((120, 92, 50)), mat('MULTIPLY', secco, 0.7)), lin((24, 20, 16)), mat('MULTIPLY', soglia(rumore(pos, 3, 3), 0.55, 0.65), secco))
    chiudi(n, L, colore, mat('ADD', 0.75, 0), alt, 0.6, 0.05)
    return m
