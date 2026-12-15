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
    """Il vettore (u, v, 0) in metri sulla faccia, e u, v separati."""
    geo = n('ShaderNodeNewGeometry')
    p = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], p.inputs[0])
    q = n('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], q.inputs[0])
    in_piedi = mat('LESS_THAN', mat('ABSOLUTE', q.outputs[2]), 0.5)
    # sui muri: lungo il muro (x se guarda a nord o a sud, y se guarda a est o a ovest) e l'altezza
    lungo = mat('ADD', mat('MULTIPLY', p.outputs[0], mat('ABSOLUTE', q.outputs[1])), mat('MULTIPLY', p.outputs[1], mat('ABSOLUTE', q.outputs[0])))
    u = mat('ADD', mat('MULTIPLY', p.outputs[0], mat('SUBTRACT', 1.0, in_piedi)), mat('MULTIPLY', lungo, in_piedi))
    v = mat('ADD', mat('MULTIPLY', p.outputs[1], mat('SUBTRACT', 1.0, in_piedi)), mat('MULTIPLY', p.outputs[2], in_piedi))
    c = n('ShaderNodeCombineXYZ'); L(u, c.inputs[0]); L(v, c.inputs[1])
    return c.outputs[0], u, v

def chiudi(n, L, colore, ruvido, alt, forza=0.6, distanza=0.004):
    """Colore, ruvidezza e rilievo nel materiale; l'altezza esce anche come AOV «rilievo» per i campioni."""
    out = n('ShaderNodeOutputMaterial'); bsdf = n('ShaderNodeBsdfPrincipled'); L(bsdf.outputs[0], out.inputs[0])
    L(colore, bsdf.inputs['Base Color']); L(ruvido, bsdf.inputs['Roughness'])
    aov = n('ShaderNodeOutputAOV'); aov.aov_name = 'rilievo'; L(alt, aov.inputs['Value'])
    bump = n('ShaderNodeBump'); bump.inputs['Strength'].default_value = forza; bump.inputs['Distance'].default_value = distanza
    L(alt, bump.inputs['Height']); L(bump.outputs[0], bsdf.inputs['Normal'])
