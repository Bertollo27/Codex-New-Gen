# Gli attrezzi comuni delle ricette dei materiali: nodi, matematica, soglie, rumore, misti e le COORDINATE in metri del
# mondo. Le coordinate (u, v) seguono la faccia: sui pavimenti e sui tetti (x, y), sui muri (lungo il muro, altezza),
# così pietre e assi non si stirano quando la forma è in piedi.
import bpy

lin = lambda c: tuple(((x / 255 + 0.055) / 1.055) ** 2.4 if x / 255 > 0.04045 else x / 255 / 12.92 for x in c) + (1,)

def materiale(nome):
    """Un materiale vuoto e i suoi attrezzi: n (nodo), L (collega), mat, vec, soglia, rumore, misto."""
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
    return m, n, L, mat, vec, soglia, rumore, misto

def coordinate(n, L, mat):
    """Il vettore (u, v, 0) in metri sulla faccia, e u, v separati.
    Superfici del luogo (pavimenti, muri, tetti, scale): coordinate del MONDO, così il disegno continua da una forma
    all'altra. Oggetti (tavolo, botte, porta…): la cottura scrive sull'oggetto ng_oggetto = 1, ng_dim (misure in metri)
    e ng_tondo (1 per cilindri, coni, sfere); il disegno segue il PEZZO, ruotato con lui, e u corre lungo il suo lato
    più lungo (la venatura lungo la gamba, le doghe intorno alla botte). Sul muro curvo (ng_curvo = spessore) u corre
    lungo la curva, in metri sul filo esterno."""
    def tra(t, a, b): return mat('ADD', a, mat('MULTIPLY', mat('SUBTRACT', b, a), t))     # a se t = 0, b se t = 1
    geo = n('ShaderNodeNewGeometry')
    p = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], p.inputs[0])
    q = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], q.inputs[0])
    in_piedi = mat('LESS_THAN', mat('ABSOLUTE', q.outputs[2]), 0.5)
    # sui muri: lungo il muro (x se guarda a nord o a sud, y se guarda a est o a ovest) e l'altezza
    lungo = mat('ADD', mat('MULTIPLY', p.outputs[0], mat('ABSOLUTE', q.outputs[1])), mat('MULTIPLY', p.outputs[1], mat('ABSOLUTE', q.outputs[0])))
    u = tra(in_piedi, p.outputs[0], lungo)
    v = tra(in_piedi, p.outputs[1], p.outputs[2])
    # sull'oggetto: coordinate e normale del pezzo, in metri
    att = lambda nome: (lambda x: (setattr(x, 'attribute_type', 'OBJECT'), setattr(x, 'attribute_name', nome), x)[2])(n('ShaderNodeAttribute'))
    oggetto, tondo = att('ng_oggetto').outputs[2], att('ng_tondo').outputs[2]   # «Fac» in Blender 4.5, «Factor» in 5.x
    d = n('ShaderNodeSeparateXYZ'); L(att('ng_dim').outputs['Vector'], d.inputs[0])
    tc = n('ShaderNodeTexCoord')
    lp = n('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], lp.inputs[0])
    ln = n('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'], ln.inputs[0])
    lx, ly, lz = (mat('MULTIPLY', lp.outputs[i], d.outputs[i]) for i in range(3))
    nx, ny = mat('ABSOLUTE', ln.outputs[0]), mat('ABSOLUTE', ln.outputs[1])
    l_piedi = mat('LESS_THAN', mat('ABSOLUTE', ln.outputs[2]), 0.5)
    # in piano: u lungo il lato più lungo
    x_lungo = mat('GREATER_THAN', d.outputs[0], mat('SUBTRACT', d.outputs[1], 0.0001))
    hu, hv = tra(x_lungo, ly, lx), tra(x_lungo, lx, ly)
    # in piedi: il giro (sui tondi l'arco, sui blocchi il lato) e l'altezza; u lungo il più lungo dei due
    raggio = mat('MULTIPLY', mat('ADD', d.outputs[0], d.outputs[1]), 0.25)
    giro = tra(tondo, mat('ADD', mat('MULTIPLY', lx, ny), mat('MULTIPLY', ly, nx)), mat('MULTIPLY', mat('ARCTAN2', ly, lx), raggio))
    largo = tra(tondo, mat('ADD', mat('MULTIPLY', d.outputs[0], ny), mat('MULTIPLY', d.outputs[1], nx)), mat('MULTIPLY', raggio, 6.2832))
    g_lungo = mat('GREATER_THAN', largo, d.outputs[2])
    vu, vv = tra(g_lungo, lz, giro), tra(g_lungo, giro, lz)
    curvo = mat('GREATER_THAN', att('ng_curvo').outputs[2], 0.0)
    u = tra(mat('MULTIPLY', curvo, in_piedi), u, mat('MULTIPLY', mat('ARCTAN2', ly, lx), raggio))
    u = tra(oggetto, u, tra(l_piedi, hu, vu))
    v = tra(oggetto, v, tra(l_piedi, hv, vv))
    c = n('ShaderNodeCombineXYZ'); L(u, c.inputs[0]); L(v, c.inputs[1])
    return c.outputs[0], u, v

def sezione(n, L, mat):
    """La cima di un muro tagliato a 2,2 m (la cottura scrive ng_taglio = 1 e ng_dim sul muro): vista dall'alto è una
    SEZIONE, non la faccia. Dà (taglio, bordo): taglio 1 sulla cima tagliata, 0 altrove; bordo = metri dalla faccia
    più vicina del muro (0 sul filo esterno, metà spessore al centro), per disegnare intonaco, paramento e cuore.
    Sul muro curvo (ng_curvo = spessore) il bordo si misura dai due giri, esterno e interno."""
    att = lambda nome: (lambda x: (setattr(x, 'attribute_type', 'OBJECT'), setattr(x, 'attribute_name', nome), x)[2])(n('ShaderNodeAttribute'))
    geo = n('ShaderNodeNewGeometry'); q = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], q.inputs[0])
    taglio = mat('MULTIPLY', att('ng_taglio').outputs[2], mat('GREATER_THAN', q.outputs[2], 0.5))
    d = n('ShaderNodeSeparateXYZ'); L(att('ng_dim').outputs['Vector'], d.inputs[0])
    lp = n('ShaderNodeSeparateXYZ'); L(n('ShaderNodeTexCoord').outputs['Object'], lp.inputs[0])
    x_sottile = mat('LESS_THAN', d.outputs[0], d.outputs[1])
    spessore = mat('MINIMUM', d.outputs[0], d.outputs[1])
    rel = mat('ADD', mat('MULTIPLY', x_sottile, mat('ABSOLUTE', lp.outputs[0])), mat('MULTIPLY', mat('SUBTRACT', 1.0, x_sottile), mat('ABSOLUTE', lp.outputs[1])))
    bordo = mat('MULTIPLY', mat('SUBTRACT', 0.5, rel), spessore)
    sp = att('ng_curvo').outputs[2]
    fuori = mat('MULTIPLY', mat('ADD', d.outputs[0], d.outputs[1]), 0.25)
    r = mat('SQRT', mat('ADD', mat('POWER', mat('MULTIPLY', lp.outputs[0], d.outputs[0]), 2.0), mat('POWER', mat('MULTIPLY', lp.outputs[1], d.outputs[1]), 2.0)))
    b_curvo = mat('MINIMUM', mat('SUBTRACT', fuori, r), mat('SUBTRACT', r, mat('SUBTRACT', fuori, sp)))
    curvo = mat('GREATER_THAN', sp, 0.0)
    bordo = mat('ADD', mat('MULTIPLY', curvo, b_curvo), mat('MULTIPLY', mat('SUBTRACT', 1.0, curvo), bordo))
    return taglio, bordo

def chiudi(n, L, colore, ruvido, alt, forza=0.6, distanza=0.004, metallo=None):
    """Colore, ruvidezza e rilievo nel materiale; l'altezza esce anche come AOV «rilievo» per i campioni.
    metallo: quanto è metallo (0-1, un numero o un'uscita), per i metalli; dove la ruggine copre torna 0."""
    out = n('ShaderNodeOutputMaterial'); bsdf = n('ShaderNodeBsdfPrincipled'); L(bsdf.outputs[0], out.inputs[0])
    L(colore, bsdf.inputs['Base Color']); L(ruvido, bsdf.inputs['Roughness'])
    if metallo is not None:
        L(metallo, bsdf.inputs['Metallic']) if not isinstance(metallo, (int, float)) else setattr(bsdf.inputs['Metallic'], 'default_value', metallo)
    aov = n('ShaderNodeOutputAOV'); aov.aov_name = 'rilievo'; L(alt, aov.inputs['Value'])
    bump = n('ShaderNodeBump'); bump.inputs['Strength'].default_value = forza; bump.inputs['Distance'].default_value = distanza
    L(alt, bump.inputs['Height']); L(bump.outputs[0], bsdf.inputs['Normal'])
