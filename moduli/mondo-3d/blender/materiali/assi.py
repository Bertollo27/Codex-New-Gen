# RICETTA «assi» della libreria dei materiali (scheda materiali/assi-di-legno/scheda.json, Nico 15/12/2026): nessuna
# immagine di partenza, tutto è procedurale. Una combinazione = RILIEVO (la forma: integro, consumato, rotto, bruciato)
# × PITTURA (tinta e vernice) × lusso (lucido) × taglio (misura delle assi). Misure in metri veri sulle coordinate del
# mondo: la stessa ricetta va su un pavimento di 2 m o di 40 m senza ripetizioni. Il seme (0, 1, 2) dà le versioni
# A, B, C. L'uscita AOV «rilievo» è l'altezza composta: i campioni la usano per confrontare ogni valore con la base.
import bpy, math

TINTE = {  # (scuro, chiaro) in sRGB 0-255
    'miele': ((112, 70, 36), (192, 142, 92)), 'chiara': ((150, 116, 78), (222, 190, 146)),
    'grigia': ((92, 86, 78), (160, 150, 136)), 'scura': ((46, 28, 18), (104, 68, 42)),
    'rossiccia': ((98, 44, 22), (170, 94, 54)),
}
VERNICI = {'azzurra': (92, 126, 140), 'rossa': (150, 52, 40), 'verde': (70, 104, 66)}
TAGLI = {'strette': (0.16, 1.6), 'larghe': (0.30, 2.2), 'ponte di nave': (0.14, 4.0)}   # larghezza, lunghezza dell'asse (m)
LUSSO = {'povero': (0.82, 1.0), 'comune': (0.62, 0.7), 'lussuoso': (0.32, 0.35)}       # ruvidezza, forza della venatura in rilievo
# gli strati di ogni rilievo (venatura, differenze, fughe e lucido valgono per tutti)
STRATI_RILIEVO = {'integro': [], 'consumato': ['usura'], 'rotto': ['usura', 'crepe', 'affossate', 'mancanti'],
                  'bruciato': ['carbone', 'scaglie', 'imbarcate']}

lin = lambda c: tuple(((x / 255 + 0.055) / 1.055) ** 2.4 if x / 255 > 0.04045 else x / 255 / 12.92 for x in c) + (1,)

def crea(nome, valori, seme=0):
    rilievo, tinta, lusso, taglio = valori['rilievo'], valori['tinta'], valori['lusso'], valori['taglio']
    vernice = None if valori['vernice'] == 'nessuna' else valori['vernice']
    strati = STRATI_RILIEVO[rilievo]
    m = bpy.data.materials.new(nome)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.clear()
    def n(t, **k):
        x = N.new(t)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def mat(op, a, b=None, c=None):          # un nodo di matematica: valori o uscite
        x = n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L(v, x.inputs[i])
        return x.outputs[0]
    def vec(op, a, k):
        x = n('ShaderNodeVectorMath', operation=op); L(a, x.inputs[0]); x.inputs[1].default_value = k; return x.outputs[0]
    def soglia(v, a, b):
        r = n('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = b
        L(v, r.inputs[0]); return r.outputs[0]
    def rumore(v, scala, dettaglio=6, ruvido=0.6, tipo='Fac'):
        x = n('ShaderNodeTexNoise'); L(v, x.inputs['Vector']); x.inputs['Scale'].default_value = scala
        x.inputs['Detail'].default_value = dettaglio; x.inputs['Roughness'].default_value = ruvido; return x.outputs[tipo]
    def misto(a, b, f):
        x = n('ShaderNodeMix', data_type='RGBA', blend_type='MIX')
        L(a, x.inputs['A']) if not isinstance(a, tuple) else setattr(x.inputs['A'], 'default_value', a)
        L(b, x.inputs['B']) if not isinstance(b, tuple) else setattr(x.inputs['B'], 'default_value', b)
        L(f, x.inputs['Factor']) if not isinstance(f, (int, float)) else setattr(x.inputs['Factor'], 'default_value', f)
        return x.outputs['Result']

    largo, lungo = TAGLI[taglio]
    rough, forza_ven = LUSSO[lusso]
    out = n('ShaderNodeOutputMaterial'); bsdf = n('ShaderNodeBsdfPrincipled'); L(bsdf.outputs[0], out.inputs[0])
    geo = n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    sep = n('ShaderNodeSeparateXYZ'); L(pos, sep.inputs[0]); X, Y = sep.outputs[0], sep.outputs[1]

    # il posato: file di assi lungo x, teste sfalsate; colore del mattone = numero casuale per asse
    posa = n('ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=0.7, squash_frequency=3)
    L(pos, posa.inputs['Vector'])
    fuga_larga = 0.012 if rilievo == 'bruciato' else 0.004
    for k, v in {'Scale': 1.0, 'Mortar Size': fuga_larga, 'Mortar Smooth': 0.3, 'Bias': 0.0, 'Brick Width': lungo, 'Row Height': largo}.items():
        posa.inputs[k].default_value = v
    posa.inputs['Color1'].default_value = (0, 0, 0, 1); posa.inputs['Color2'].default_value = (1, 1, 1, 1); posa.inputs['Mortar'].default_value = (0, 0, 0, 1)
    caso = posa.outputs['Color']; fuga = posa.outputs['Fac']
    caso_v = mat('ADD', caso, 0)                                  # il caso come numero

    # venatura: onde lungo x stirate e spostate per asse; fibra fine
    spost = n('ShaderNodeCombineXYZ'); k37 = mat('MULTIPLY', caso_v, 37.0 + seme); L(k37, spost.inputs[0]); L(k37, spost.inputs[1])
    vv = n('ShaderNodeVectorMath', operation='ADD'); L(vec('MULTIPLY', pos, (0.25, 4.0, 1.0)), vv.inputs[0]); L(spost.outputs[0], vv.inputs[1])
    onda = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', wave_profile='SAW'); L(vv.outputs[0], onda.inputs['Vector'])
    for k, v in {'Scale': 3.0, 'Distortion': 6.0, 'Detail': 4, 'Detail Scale': 1.5}.items(): onda.inputs[k].default_value = v
    ven = onda.outputs['Fac']
    fibra = rumore(vec('MULTIPLY', pos, (0.08, 3.0, 1.0)), 60, 8)
    tono = mat('MULTIPLY_ADD', ven, 0.35, fibra)
    tono = mat('MULTIPLY_ADD', mat('SUBTRACT', caso_v, 0.5), 0.6, tono)

    # ---- RILIEVO: le maschere della forma ----
    alt = mat('MULTIPLY', ven, 0.03 * forza_ven)                          # venatura in rilievo
    usura = crepe = affossate = mancanti = carbone = scaglie = None
    if 'usura' in strati:        # consumato/rotto: dove si cammina il legno si consuma, la venatura tenera scava
        usura = soglia(rumore(vec('MULTIPLY', pos, (0.4, 2.5, 1.0)), 2.5, 8), 0.5, 0.75)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', ven, usura), 0.05, alt)
    if 'crepe' in strati:        # rotto: crepe lunghe lungo la venatura
        vor = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.15, 3.0, 1.0)), vor.inputs['Vector']); vor.inputs['Scale'].default_value = 6
        crepe = mat('MULTIPLY', soglia(vor.outputs['Distance'], 0.0, 0.05), -1.0)   # 1 fuori, 0 nella crepa → invertito sotto
        crepe = mat('MULTIPLY', mat('ADD', crepe, 1.0), soglia(rumore(pos, 1.2, 4), 0.42, 0.5))   # solo in alcune zone
        alt = mat('MULTIPLY_ADD', crepe, -1.2, alt)
    if 'affossate' in strati:    # rotto: assi spezzate e incassate, inclinate
        affossate = mat('MULTIPLY', mat('GREATER_THAN', caso_v, 0.72), mat('LESS_THAN', caso_v, 0.9))
        incl = mat('MULTIPLY_ADD', mat('SINE', mat('MULTIPLY_ADD', X, 1.9, mat('MULTIPLY', caso_v, 11.0))), 0.5, -0.6)
        alt = mat('MULTIPLY_ADD', affossate, incl, alt)
    if 'mancanti' in strati:     # rotto: assi sparite, il buio sotto
        rotta = soglia(rumore(vec('MULTIPLY', pos, (0.5, 6.0, 1.0)), 1.5, 4, 0.7), 0.44, 0.46)   # spezzata a metà, bordo frastagliato
        mancanti = mat('MULTIPLY', mat('GREATER_THAN', caso_v, 0.93), rotta)
        alt = mat('MULTIPLY_ADD', mancanti, -3.0, alt)
    if 'carbone' in strati:      # bruciato: zone carbonizzate a macchia, più forti in mezzo
        # il fuoco segue le assi: ogni asse brucia di più o di meno (caso), la macchia larga dice dove è passato
        fuoco = mat('MULTIPLY_ADD', rumore(vec('MULTIPLY', pos, (0.35, 1.0, 1.0)), 0.6, 2, 0.4), 0.7, mat('MULTIPLY', caso_v, 0.35))
        carbone = soglia(fuoco, 0.55, 0.62)
    if 'scaglie' in strati:      # bruciato: il carbone si spacca a scaglie (pelle d'alligatore)
        sv = n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); L(vec('MULTIPLY', pos, (0.45, 1.3, 1.0)), sv.inputs['Vector']); sv.inputs['Scale'].default_value = 9
        scaglie = soglia(sv.outputs['Distance'], 0.0, 0.05)                                       # 0 nella spaccatura
        peso = carbone if carbone else 1.0
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', mat('SUBTRACT', scaglie, 1.0), peso), 1.5, alt)
        alt = mat('MULTIPLY_ADD', mat('MULTIPLY', rumore(pos, 40, 3), peso), 0.15, alt)
    if 'imbarcate' in strati:    # bruciato: le assi si imbarcano (bordi alti, centro basso)
        coppa = mat('COSINE', mat('MULTIPLY', Y, 2 * math.pi / largo))
        alt = mat('MULTIPLY_ADD', coppa, 0.35, alt)
    alt = mat('MULTIPLY_ADD', fuga, -1.0, alt)

    # ---- PITTURA: colore sopra la forma ----
    rampa = n('ShaderNodeValToRGB'); scuro, chiaro = TINTE[tinta]
    rampa.color_ramp.elements[0].position = 0.15; rampa.color_ramp.elements[0].color = lin(scuro)
    rampa.color_ramp.elements[1].position = 0.95; rampa.color_ramp.elements[1].color = lin(chiaro)
    L(tono, rampa.inputs[0]); colore = rampa.outputs[0]
    ruvido = mat('ADD', rough, 0)
    if vernice:
        scrost = soglia(rumore(vec('MULTIPLY', pos, (0.6, 6.0, 1.0)), 3, 10, 0.7), 0.45, 0.47)
        if usura: scrost = mat('MULTIPLY', scrost, mat('SUBTRACT', 1.0, mat('MULTIPLY', usura, 0.6)))
        colore = misto(colore, lin(VERNICI[vernice]), scrost)
    if usura:
        colore = misto(colore, lin(TINTE['grigia'][1]), mat('MULTIPLY', usura, 0.3))
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', usura, 0.9))
    if crepe:
        colore = misto(colore, (0.02, 0.015, 0.01, 1), crepe)
    if affossate:
        colore = misto(colore, (0.0, 0.0, 0.0, 1), mat('MULTIPLY', affossate, mat('MULTIPLY_ADD', incl, -0.3, 0.3)))
    if carbone:
        nero = misto((0.045, 0.042, 0.04, 1), (0.014, 0.012, 0.011, 1), scaglie if scaglie else 1.0)   # scaglie nere, cenere grigia nelle spaccature
        colore = misto(colore, nero, carbone)
        ruvido = mat('MAXIMUM', ruvido, mat('MULTIPLY', carbone, 0.95))
        strinato = mat('SUBTRACT', soglia(fuoco, 0.47, 0.53), soglia(fuoco, 0.56, 0.6))   # al margine del carbone il legno strinato
        colore = misto(colore, lin((70, 34, 16)), mat('MULTIPLY', strinato, 0.7))
    if mancanti:
        colore = misto(colore, misto((0.004, 0.003, 0.002, 1), lin((40, 30, 22)), soglia(rumore(pos, 3, 2), 0.4, 0.7)), mancanti)   # il vuoto sotto, polvere e buio
    colore = misto(colore, (0.01, 0.008, 0.006, 1), fuga)
    L(colore, bsdf.inputs['Base Color']); L(ruvido, bsdf.inputs['Roughness'])
    aov = n('ShaderNodeOutputAOV'); aov.aov_name = 'rilievo'; L(alt, aov.inputs['Value'])
    bump = n('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.004
    L(alt, bump.inputs['Height']); L(bump.outputs[0], bsdf.inputs['Normal'])
    return m
