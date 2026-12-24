# Decimazione con memoria: la stessa geometria (stessi vertici e colori) non si decima due volte.
# Serve alla modalità banco: col solo lusso che cambia, muri (e spesso il pavimento) restano identici,
# e la decimazione di una griglia da mezzo milione di vertici costa ~10 s. Il risultato è lo stesso della decimazione fresca.
import hashlib, os, tempfile
import numpy as np

def cartella():
    c = os.environ.get("MOTORE_CACHE") or os.path.join(tempfile.gettempdir(), "motore-modelli-cache")
    os.makedirs(c, exist_ok=True); return c

def _chiave(me, rapporto):
    import bpy
    h = hashlib.sha1(f"{bpy.app.version_string}|{rapporto}|{len(me.vertices)}|{len(me.polygons)}".encode())
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); h.update(co.tobytes())
    for at in me.color_attributes:
        c = np.empty(len(at.data) * 4, np.float32); at.data.foreach_get("color", c); h.update(at.name.encode()); h.update(c.tobytes())
    return h.hexdigest()

def decima(o, rapporto):
    """Applica a «o» la decimazione al rapporto dato, riusando quella già calcolata per la stessa geometria."""
    import bpy
    me = o.data; k = _chiave(me, rapporto); p = os.path.join(cartella(), k + ".npz")
    if os.path.exists(p):
        z = np.load(p); n = new = bpy.data.meshes.new(me.name)
        new.vertices.add(len(z["co"]) // 3); new.vertices.foreach_set("co", z["co"])
        new.loops.add(len(z["vi"])); new.loops.foreach_set("vertex_index", z["vi"])
        new.polygons.add(len(z["ls"])); new.polygons.foreach_set("loop_start", z["ls"]); new.polygons.foreach_set("loop_total", z["lt"])
        new.update()
        for nome in z["nomi"]:
            at = new.color_attributes.new(str(nome), "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", z["col_" + str(nome)])
        for m in me.materials: new.materials.append(m)
        new.shade_smooth(); o.data = new; bpy.data.meshes.remove(me)
        return "riusata"
    d = o.modifiers.new("dec", "DECIMATE"); d.ratio = rapporto
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=d.name)
    me = o.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
    cols = {}
    for at in me.color_attributes:
        if at.domain == "POINT":
            c = np.empty(len(at.data) * 4, np.float32); at.data.foreach_get("color", c); cols["col_" + at.name] = c
    tmp = p + ".tmp.npz"
    np.savez(tmp, co=co, vi=vi, ls=ls, lt=lt, nomi=np.array([n[4:] for n in cols]), **cols); os.replace(tmp, p)
    return "calcolata"
