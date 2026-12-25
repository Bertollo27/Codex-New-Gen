# Scena comune agli attrezzi (di bottega e agricoli): muro a foglio con le impronte fitte dove qualcosa lo tocca,
# pavimento (terra battuta, assi di stalla, aia) a foglio con le impronte sotto gli appoggi, trucioli di pialla e
# scaglie. Si carica con exec dentro la forma dopo attrezzi_geo.py (stesso spazio dei nomi: pezzo, unisci, griglia,
# rumore, smooth, mescola, TIN, COL, mondo…). I fogli radi hanno un passo di 1-2 cm: sopra ~12 cicli/m il rumore
# fa onde a zig zag, quindi i loro colori usano solo rumore lento; il dettaglio fine sta nelle impronte e nei pezzi.
SC_IMPR_P = []; SC_IMPR_M = []
SC = {"YW": None, "pietra": False, "colore_muro": None, "colore_pav": None, "col_pav": None, "col_muro": None}

def sc_impronta_pav(nome, cx, cy, rx, ry, *parti):
    SC_IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)

def sc_impronta_muro(nome, cx, cz, rx, rz, *parti):
    SC_IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)

def sc_muro(YW, x0, x1, z1, colore, extra, pietra=False, buco=None):
    """Muro a foglio nel piano y = YW (la faccia guarda verso -Y). buco = (x0, x1, z0, z1) apertura."""
    SC["YW"] = YW; SC["pietra"] = pietra; SC["colore_muro"] = extra; SC["col_muro"] = colore
    passo = 0.012 if pietra else 0.02; xs = np.arange(x0, x1 + 1e-6, passo); zs = np.arange(0.0, z1 + 1e-6, passo)
    X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); bm = griglia(np.stack([X_, np.full_like(X_, YW), Z_], -1))
    if buco:
        bm.faces.ensure_lookup_table(); a, b, c, d = buco
        via = [f for f in bm.faces if (lambda q: a < q.x < b and c < q.z < d)(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=via, context="FACES")
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, foglio=0.012, extra=extra, posa=mondo)
    unisci("muro", "pavimento")

def sc_pavimento(x0, x1, y0, y1, colore, extra, passo=0.02):
    SC["colore_pav"] = extra; SC["col_pav"] = colore
    xs = np.arange(x0, x1 + 1e-6, passo); ys = np.r_[np.arange(y0, y1 - 1e-6, passo), y1]
    X_, Y_ = np.meshgrid(xs, ys, indexing="ij"); bm = griglia(np.stack([X_, Y_, np.zeros_like(X_)], -1))
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, foglio=0.012, extra=extra, posa=mondo)

def sc_impronte():
    """Fogli fitti (3,4 mm) sotto ciò che tocca pavimento e muro: il controllo dei contatti misura da vertice a vertice."""
    YW = SC["YW"]
    for nome, x0, x1, y0, y1 in SC_IMPR_P:
        xs = np.arange(x0, x1 + 1e-6, 0.0034); ys = np.arange(y0, min(y1, (YW if YW is not None else 99.0) - 0.001) + 1e-6, 0.0034)
        if len(xs) < 2 or len(ys) < 2: continue
        X_, Y_ = np.meshgrid(xs, ys, indexing="ij"); bm = griglia(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))
        for f in bm.faces:
            if f.normal[2] < 0: f.normal_flip()
        pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=SC["col_pav"], foglio=0.0006, extra=SC["colore_pav"], posa=mondo)
    for nome, x0, x1, z0, z1 in SC_IMPR_M:
        xs = np.arange(x0, x1 + 1e-6, 0.0034); zs = np.arange(max(0.0, z0), z1 + 1e-6, 0.0034)
        X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); bm = griglia(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        for f in bm.faces:
            if f.normal[1] > 0: f.normal_flip()
        pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=SC["col_muro"], foglio=0.0006, extra=SC["colore_muro"], posa=mondo)

def sc_unisci_bm(lista):
    tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
    for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
    bpy.data.meshes.remove(me); return tot

def sc_trucioli(nome, cx, cy, n, z0, seme, sparsi=0.12, base=None, larghi=(0.015, 0.035), lunghi=(0.16, 0.42)):
    """Trucioli di pialla: nastri lunghi che partono piatti e si arrotolano a spirale; un solo pezzo a foglio."""
    gt = np.random.default_rng(seme); bms = []
    for k in range(n):
        w = gt.uniform(*larghi); l = gt.uniform(*lunghi); r0 = gt.uniform(0.01, 0.022); s0 = l * gt.uniform(0.05, 0.2)
        s = np.linspace(0, l, max(12, int(l / 0.004))); deriva = gt.normal(0, 0.15); pts = []
        for si in s:
            if si < s0: pts.append((si, 0.0, 0.0))
            else:
                r = r0 * (1 - 0.35 * (si - s0) / max(l - s0, 1e-6)); th = (si - s0) / r0
                pts.append((s0 + r * math.sin(th), deriva * (si - s0) + w * 1.1 * th / (2 * math.pi), r * (1 - math.cos(th))))
        pts = np.array(pts); Pg = np.stack([pts + np.array([0, (j - 1) * w / 2, 0]) for j in range(3)], 1)
        bm = griglia(Pg); a = gt.uniform(0, 2 * math.pi); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        x, y = cx + gt.normal(0, sparsi), cy + gt.normal(0, sparsi * 0.5); zb = (z0(x, y) if callable(z0) else z0) + 0.0004
        for v in bm.verts: v.co = tuple(Rz @ np.array(v.co) + np.array([x, y, zb]))
        bms.append(bm)
    pezzo(nome, sc_unisci_bm(bms), 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.0007, posa=mondo,
          extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["truciolo"], 0.55) * (1.05 + 0.1 * smooth(-0.5, 0.5, rumore(P, 30, 2, 701)))[:, None])
    if base: unisci(nome, base)
    return nome

def sc_scaglie(nome, cx, cy, n, z0, seme, sparsi=0.15, base=None):
    """Scaglie di ferro della forgia: lamelle nere sottili e storte, sparse a terra attorno all'incudine."""
    gs = np.random.default_rng(seme); bms = []
    for k in range(n):
        r = gs.uniform(0.004, 0.012); m = 7; A = np.sort(gs.uniform(0, 2 * math.pi, m)); rr = r * gs.uniform(0.6, 1.0, m)
        x, y = cx + gs.normal(0, sparsi), cy + gs.normal(0, sparsi)
        Pg = np.array([[[x + rr_ * math.cos(a) * t, y + rr_ * math.sin(a) * t, z0 + 0.0005 + 0.0015 * t * gs.random()] for a, rr_ in zip(list(A) + [A[0]], list(rr) + [rr[0]])] for t in (0.0, 0.5, 1.0)])
        bms.append(griglia(Pg))
    pezzo(nome, sc_unisci_bm(bms), 0.0012, 2, smusso=0.0, spigoli=0.0, foglio=0.0008, materia="metallo", colore=np.array([0.05, 0.048, 0.045]), posa=mondo)
    if base: unisci(nome, base)
    return nome

def colore_pietre(P, c, tinte, alto=0.17, largo=0.24, malta=(0.62, 0.6, 0.55)):
    """Muro di pietre a corsi irregolari: giunti di malta, pietre di toni diversi (senza rumore veloce)."""
    X, Z = P[:, 0], P[:, 2]
    rows = np.floor(Z / alto + 0.3 * np.sin(X * 3)); jit = (np.sin(rows * 12.9898) * 43758.5453) % 1
    xx = X / (largo + 0.1 * jit) + rows * 0.5; cell = np.floor(xx); fx = xx - cell; fz = (Z / alto + 0.3 * np.sin(X * 3)) - rows
    giunto = np.maximum(smooth(0.07, 0.0, np.minimum(fx, 1 - fx)), smooth(0.09, 0.0, np.minimum(fz, 1 - fz)))
    idx = ((np.sin(cell * 78.233 + rows * 12.9898) * 43758.5453) % 1 * len(tinte)).astype(int) % len(tinte)
    cp = np.array(tinte)[idx] * (0.85 + 0.2 * ((np.sin(cell * 3.1 + rows * 7.7) * 9999.1) % 1))[:, None]
    return cp * (1 - giunto[:, None]) + lin(malta)[None, :] * giunto[:, None]
