# Anello «modello»: salva il modello (.blend, .glb leggero) e il registro .json con tutto ciò che la catena ha deciso.
import json, os
import numpy as np

def esegui(S):
    import bpy, legno
    os.makedirs(S.out, exist_ok=True)
    pezzi = legno.pezzi; nome = S.pezzo
    tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in pezzi)
    xs = np.concatenate([legno.leggi(o)[0] for o in pezzi]); ing = (xs.max(0) - xs.min(0)).round(3).tolist()
    # ingombro nelle coordinate del pezzo (prima della posa), intero e oltre i 62 cm: serve al controllo delle compenetrazioni
    alto = xs[xs[:, 2] > 0.62]
    ingombro_locale = {"tutto": np.r_[xs.min(0), xs.max(0)].round(4).tolist(),
                       "sopra_062": np.r_[alto.min(0), alto.max(0)].round(4).tolist() if len(alto) else None}
    if os.environ.get("MOTORE_BANCO") == "1" and S.ricetta.get("posa") is not None:
        # modalità banco: niente .blend; un solo glb già al suo posto nella scena (stessa decimazione del montaggio, 20%)
        import math, mathutils
        x, y, gradi = S.ricetta["posa"]
        M = mathutils.Matrix.Translation((x, y, 0)) @ mathutils.Matrix.Rotation(math.radians(gradi), 4, "Z")
        bpy.ops.object.select_all(action="DESELECT")
        for o in pezzi:
            o.matrix_world = M @ o.matrix_world; o.select_set(True)
            r_ = 0.2 * legno.VOXEL_SCALA ** 2               # la rifusione rada ha già tolto quella parte di triangoli
            if o.get("foglio"): r_ = 0.2                     # i fogli (tovaglia) non passano dalla rifusione: si decimano come prima
            if r_ < 0.95: d = o.modifiers.new("dec", "DECIMATE"); d.ratio = r_
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(S.out.rstrip("/\\") + ".glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_vertex_color="ACTIVE")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.out, f"{nome}.blend"))
        for o in pezzi:                                    # glb leggero per il banco: decimazione al 22%
            d = o.modifiers.new("dec", "DECIMATE"); d.ratio = 0.22
        bpy.ops.export_scene.gltf(filepath=os.path.join(S.out, f"{nome}.glb"), export_format="GLB", export_apply=True,
                                  export_vertex_color="ACTIVE", export_all_vertex_colors=False)
        for o in pezzi: o.modifiers.clear()
    S.registro_catena["anelli"] = S.tempi
    j = {"pezzo": nome, "seme": S.seme, "ricetta": S.ricetta, "ingombro_m": ing,
         "W/H": round(ing[0] / ing[2], 3), "D/H": round(ing[1] / ing[2], 3), "triangoli_pieni": tri, "ingombro_locale": ingombro_locale,
         "contorno_piano": [[round(float(x), 4), round(float(y), 4)] for x, y in S.ns["POLY"]] if S.ns.get("POLY") else None, "pezzi": len(pezzi),
         "spigoli_vivi_frazione": legno.REG_SPIGOLI, "difetti": legno.DIFETTI, "misure": S.ns.get("M"), "regole": S.R.registro,
         "passaggio": S.ns.get("LATO_P"), "controllo": getattr(S, "controllo", None), "catena": S.registro_catena}
    json.dump(j, open(os.path.join(S.out, f"{nome}.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print("FATTO", nome, ing, tri, len(pezzi), "controllo:", (getattr(S, "controllo", None) or {}).get("esito"))
