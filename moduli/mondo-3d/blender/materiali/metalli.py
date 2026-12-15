# RICETTA «metalli» della libreria dei materiali (scheda materiali/metalli/scheda.json, Nico 15/12/2026): ferro, bronzo,
# ottone e oro degli oggetti. Procedurale. Una combinazione = METALLO × LAVORAZIONE (battuto, fuso, lucidato) × RILIEVO
# (integro, graffiato, ammaccato, annerito: il metallo non brucia) × OSSIDO (nessuno, ruggine, verderame).
# Il metallo è metallo vero (Metallic 1); dove l'ossido copre torna una superficie opaca e porosa.
from nodi import chiudi, coordinate, lin, materiale

METALLI = {  # (scuro, chiaro) in sRGB 0-255
    'ferro': ((62, 62, 64), (128, 128, 132)), 'bronzo': ((120, 76, 36), (190, 136, 72)),
    'ottone': ((150, 118, 52), (214, 182, 100)), 'oro': ((176, 128, 40), (242, 200, 96)),
}
LAVORAZIONE = {'battuto': 0.5, 'fuso': 0.38, 'lucidato': 0.16}   # ruvidezza
STRATI_RILIEVO = {'integro': [], 'graffiato': ['graffi'], 'ammaccato': ['graffi', 'ammaccature'], 'annerito': ['fuliggine']}

def crea(nome, valori, seme=0):
    metallo, lav, rilievo, ossido = valori['metallo'], valori['lavorazione'], valori['rilievo'], valori['ossido']
    strati = STRATI_RILIEVO[rilievo]
    m, n, L, mat, vec, soglia, rumore, misto = materiale(nome)
    pos, U, V = coordinate(n, L, mat)
    pos = vec('ADD', pos, (seme * 3.3, seme * 5.1, 0))

    # ---- la LAVORAZIONE: i colpi di martello (faccette tonde di una decina di cm, leggibili dall'alto), la pelle della fusione, il lucido ----
    alt = mat('MULTIPLY', rumore(pos, 30, 4), 0.05)
    tono = mat('MULTIPLY_ADD', rumore(pos, 3, 4), 0.5, 0.25)
    if lav == 'battuto':
        mart = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, mart.inputs['Vector']); mart.inputs['Scale'].default_value = 9
        colpo = mat('POWER', mart.outputs['Distance'], 2.0)
        alt = mat('MULTIPLY_ADD', colpo, 0.6, alt)
        tono = mat('MULTIPLY_ADD', mat('ADD', mart.outputs['Color'], 0), 0.12, mat('MULTIPLY_ADD', colpo, -0.35, tono))
    elif lav == 'fuso':
        alt = mat('MULTIPLY_ADD', rumore(pos, 12, 6, 0.7), 0.25, alt)

    # ---- RILIEVO ----
    graffi = ammacc = fuliggine = None
    if 'graffi' in strati:       # graffiato: righe fini e lucide, a fasci, in versi diversi
        g1 = rumore(vec('MULTIPLY', pos, (0.05, 8.0, 1.0)), 30, 2)
        graffi = mat('MULTIPLY', soglia(g1, 0.57, 0.6), soglia(rumore(pos, 2, 3), 0.48, 0.6))
        alt = mat('MULTIPLY_ADD', graffi, -0.8, alt)
    if 'ammaccature' in strati:  # ammaccato: conche larghe e un bordo piegato
        am = n('ShaderNodeTexVoronoi', feature='F1'); L(pos, am.inputs['Vector']); am.inputs['Scale'].default_value = 3
        ammacc = mat('MULTIPLY', soglia(am.outputs['Distance'], 0.0, 0.14), mat('GREATER_THAN', mat('ADD', am.outputs['Color'], 0), 0.45))
        ammacc = mat('MULTIPLY', mat('SUBTRACT', 1.0, ammacc), mat('GREATER_THAN', mat('ADD', am.outputs['Color'], 0), 0.45))
        alt = mat('MULTIPLY_ADD', ammacc, -1.0, alt)
    if 'fuliggine' in strati:    # annerito: il fuoco non lo brucia, lo copre di nero e iridescenze
        fuliggine = soglia(rumore(pos, 1.2, 3, 0.5), 0.36, 0.56)

    # ---- PITTURA ----
    scuro, chiaro = METALLI[metallo]
    rampa = n('ShaderNodeValToRGB'); rampa.color_ramp.elements[0].position = 0.1; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', LAVORAZIONE[lav], 0)
    metallico = mat('ADD', 1.0, 0)
    if graffi:
        colore = misto(colore, lin(tuple(min(255, c + 50) for c in chiaro)), graffi)
    if ammacc:
        colore = misto(colore, misto(lin(scuro), (0.02, 0.02, 0.02, 1), 0.5), mat('MULTIPLY', ammacc, 0.5))
    if fuliggine:
        colore = misto(colore, misto((0.02, 0.018, 0.02, 1), lin((70, 46, 80)), soglia(rumore(pos, 6, 3), 0.6, 0.75)), fuliggine)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', fuliggine, 0.8))
    if ossido != 'nessuno':      # ruggine (ferro) o verderame (bronzo, ottone): parte dai bordi e dalle conche, opaca
        base = soglia(mat('MULTIPLY_ADD', rumore(pos, 2.2, 6, 0.7), 1.0, mat('MULTIPLY', ammacc, 0.3) if ammacc else 0.0), 0.46, 0.6)
        if ossido == 'ruggine':
            ox = misto(lin((96, 42, 18)), lin((170, 88, 38)), soglia(rumore(pos, 14, 5), 0.35, 0.7))
        else:
            ox = misto(lin((64, 130, 108)), lin((124, 176, 150)), soglia(rumore(pos, 14, 5), 0.35, 0.7))
        colore = misto(colore, ox, base)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', base, 0.95))
        metallico = mat('SUBTRACT', 1.0, base)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', base, rumore(pos, 40, 4)), 0.4, alt)
    chiudi(n, L, colore, ruvido, alt, 0.4, 0.004, metallico)
    return m
