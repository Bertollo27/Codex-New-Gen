# Prova della varietà (passo 6 della specifica, «scostamenti corretti»): 20 sedie dallo stesso script con semi diversi,
# sagome in 3 viste confrontate fra loro come le 5 sedie vere dello studio O1223 (stesse funzioni: sagome3.py).
# Passa se la mediana delle differenze fra rifatte è >= metà della mediana fra vere e il massimo non supera il massimo fra vere.
# Uso: python3 varieta_sedie.py CARTELLA_TEMP [N]
import sys, os, json, subprocess, itertools
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/mnt/project-files/ricerca-reale/oggetti/O1223-mobili/script")
import sagome3 as sg
TMP = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ref = json.load(open("/mnt/project-files/ricerca-reale/oggetti/O1223-mobili/prova-cieca-sedia-1.json"))
M = []; prop = []
for s in range(101, 101 + N):
    out = os.path.join(TMP, f"s{s}")
    if not os.path.exists(os.path.join(out, "sedia.glb")):
        subprocess.run([sys.executable, os.path.join(QUI, "sedia.py"), str(s), out], check=True, capture_output=True)
    P = sg.punti(os.path.join(out, "sedia.glb"))
    m, ext = sg.maschere(P); M.append(m)
    j = json.load(open(os.path.join(out, "sedia.json"))); prop.append((j["W/H"], j["D/H"]))
d = [sg.dev(M[a], M[b]) for a, b in itertools.combinations(range(N), 2)]
R = ref["R"]; med, mx = float(np.median(d)), float(np.max(d))
esito = {"n": N, "mediana": round(med, 3), "min": round(min(d), 3), "max": round(mx, 3),
         "riferimento_veri": {"mediana": round(R["mediana"], 3), "max": round(R["max"], 3)},
         "sotto_meta": int(sum(x < R["mediana"] / 2 for x in d)), "coppie": len(d),
         "W_su_H": [round(min(p[0] for p in prop), 2), round(max(p[0] for p in prop), 2)],
         "D_su_H": [round(min(p[1] for p in prop), 2), round(max(p[1] for p in prop), 2)],
         "campo_veri_W_su_H": [round(min(ref["W_su_H"]), 2), round(max(ref["W_su_H"]), 2)],
         "campo_veri_D_su_H": [round(min(ref["D_su_H"]), 2), round(max(ref["D_su_H"]), 2)]}
esito["passa"] = med >= R["mediana"] / 2 and mx <= R["max"]
print(json.dumps(esito, ensure_ascii=False, indent=1))
json.dump(esito, open(os.path.join(QUI, "..", "uscite", "varieta-sedie.json"), "w"), indent=1, ensure_ascii=False)
