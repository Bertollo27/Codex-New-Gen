"""Regioni del modello divise lungo i solchi e i salti di colore, per dare il nome a una regione intera.

Le armature scolpite tutte d'un pezzo (Vulkaros, 22/12) non hanno isole separate: i pezzi si staccano solo dove la
superficie fa un solco o dove cambia il colore. Qui il modello si divide in regioni tagliando i lati in solco (stessa
misura del «taglio nel solco» del Banco: normali lisciate sui vicini, piega verso l'interno) o con un salto di colore
della trama; le regioni troppo piccole si uniscono alla vicina con cui hanno più bordo. Poi ogni regione prende il tipo
più votato dai suoi triangoli, se il voto è abbastanza netto.
"""
import numpy as np


def lati_e_lunghezze(v, saldati, unici=None):
    """Coppie di triangoli con un lato in comune (vertici saldati) e la lunghezza di quel lato."""
    nt = len(saldati)
    e = np.vstack([saldati[:, [0, 1]], saldati[:, [1, 2]], saldati[:, [2, 0]]]).astype(np.int64)
    e.sort(1)
    fi = np.tile(np.arange(nt), 3)
    k = e[:, 0] * (int(saldati.max()) + 1) + e[:, 1]
    o = np.argsort(k, kind='stable')
    k, fi, e = k[o], fi[o], e[o]
    pr = np.where(k[1:] == k[:-1])[0]
    A, B = fi[pr], fi[pr + 1]
    vu = unici if unici is not None else np.unique(np.round(v, 5), axis=0)
    lung = np.linalg.norm(vu[e[pr, 0]] - vu[e[pr, 1]], axis=1)
    return A, B, lung


def colore_triangoli(m, ids=None):
    """Colore della trama sotto il centro di ogni triangolo (0-255), o il colore base."""
    ids = np.arange(len(m.t)) if ids is None else ids
    rgb = (np.clip(m.colore[ids], 0, 1) * 255).astype(np.float32)
    uv = m.uv[ids].mean(1)
    for i, tr in enumerate(m.trame):
        s = m.mat[ids] == i
        h, w = tr.shape[:2]
        x = (np.mod(uv[s, 0], 1) * (w - 1)).astype(int)
        y = (np.mod(uv[s, 1], 1) * (h - 1)).astype(int)
        rgb[s] = tr[y, x]
    return rgb


def lab_di(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def solco_lati(V, T, A, B, giri=3):
    """Quanto ogni lato sta in un solco (> 0 dove la superficie si piega verso l'interno), come solco.ts del Banco."""
    from scipy import sparse
    nt = len(T)
    M = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    area = np.linalg.norm(M, axis=1) / 2
    N = M / (2 * area[:, None] + 1e-20)
    C = V[T].mean(1)
    adj = sparse.coo_matrix((np.ones(len(A) * 2), (np.r_[A, B], np.r_[B, A])), shape=(nt, nt)).tocsr()
    for _ in range(giri):
        M = M + adj @ M
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-20
    d = C[B] - C[A]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-20
    piega = lambda X: np.maximum(((X[A] - X[B]) * d).sum(1), 0)  # noqa: E731
    return 2 * piega(M) + piega(N), area


def _unisci_piccole(reg, area, A, B, lung, minimo):
    """Le regioni sotto `minimo` dell'area si uniscono alla vicina con più bordo in comune."""
    from scipy import sparse
    tot = area.sum()
    for _ in range(8):
        ar = np.bincount(reg, weights=area)
        piccola = ar[reg] < minimo * tot
        if not piccola.any():
            break
        # bordo in comune fra regioni diverse, pesato con la lunghezza del lato
        ra, rb = reg[A], reg[B]
        diverse = ra != rb
        da = np.r_[ra[diverse], rb[diverse]]
        a = np.r_[rb[diverse], ra[diverse]]
        w = np.r_[lung[diverse], lung[diverse]]
        piccola_reg = ar < minimo * tot
        sel = piccola_reg[da]
        if not sel.any():
            break
        bordo = sparse.coo_matrix((w[sel], (da[sel], a[sel])), shape=(len(ar), len(ar))).tocsr()
        verso = np.asarray(bordo.argmax(1)).ravel()
        ha = np.asarray(bordo.max(1).todense()).ravel() > 0
        mappa = np.arange(len(ar))
        # ogni piccola va verso la vicina con più bordo; si risolvono le catene
        mappa[ha] = verso[ha]
        for _k in range(20):
            nuova = mappa[mappa]
            if (nuova == mappa).all():
                break
            mappa = nuova
        reg = mappa[reg]
        _u, reg = np.unique(reg, return_inverse=True)
    return reg


def regioni(V, T, A, B, lung, colore_lab, solco_max=0.35, colore_max=18.0, minimo=0.002, etichette=None,
            solco_debole=None, colore_debole=None, grande=None, livelli=(), ridivise=False):
    """Etichetta di regione per triangolo. Si taglia dove il solco supera solco_max o il colore cambia più di colore_max
    (ΔE); con `etichette` (la proposta per triangolo) si taglia anche dove i voti cambiano tipo e c'è almeno un solco o
    un cambio di colore debole (cintura e busto di Vulkaros, maniche e veste del vescovo, 22/12). Le regioni sotto
    `minimo` dell'area si uniscono alla vicina con più bordo in comune. Le regioni più grandi di `grande` (quota
    dell'area) si ridividono con soglie più strette, un livello alla volta (`livelli` = [[solco, colore], …]): su Ivorae
    abito, pelle e velo erano una regione sola (99,5%). Con `ridivise` torna anche la maschera dei triangoli che stavano
    in una regione grande (le loro regioni sono pezzi di ridivisione, meno affidabili)."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    nt = len(T)
    q, area = solco_lati(V, T, A, B)
    dE = np.linalg.norm(colore_lab[A] - colore_lab[B], axis=1)
    tieni = (q < solco_max) & (dE < colore_max)
    if etichette is not None and (solco_debole is not None or colore_debole is not None):
        debole = np.zeros(len(A), bool)
        if solco_debole is not None:
            debole |= q >= solco_debole
        if colore_debole is not None:
            debole |= dE >= colore_debole
        tieni &= ~(debole & (etichette[A] != etichette[B]))
    g = sparse.coo_matrix((np.ones(tieni.sum()), (A[tieni], B[tieni])), shape=(nt, nt))
    _n, reg = connected_components(g, directed=False)
    tot = area.sum()
    rid = np.zeros(nt, bool)
    reg0 = reg.copy()
    for sl, cl in (livelli if grande else ()):
        ar = np.bincount(reg, weights=area)
        big = (ar > grande * tot)[reg]
        if not big.any():
            break
        rid |= big
        tieni &= ~(big[A] & big[B] & ((q >= sl) | (dE >= cl)))
        g = sparse.coo_matrix((np.ones(tieni.sum()), (A[tieni], B[tieni])), shape=(nt, nt))
        _n, reg = connected_components(g, directed=False)
    reg = _unisci_piccole(reg, area, A, B, lung, minimo)
    return (reg, area, rid, _unisci_piccole(reg0, area, A, B, lung, minimo)) if ridivise else (reg, area)


def nome_alle_regioni(reg, area, voti_pesati, visto, netto=0.5, max_quota=0.5):
    """Per ogni regione il tipo più votato (somma dei voti dei triangoli visti, pesata con l'area). Torna (tipo per
    regione o −1, quota del vincitore). Una regione più grande di max_quota del modello o con voto non netto: −1."""
    nr = reg.max() + 1
    K = voti_pesati.shape[1]
    vis = visto > 0
    Wt = voti_pesati[vis] * area[vis, None]
    tot = np.zeros((nr, K))
    np.add.at(tot, reg[vis], Wt)
    s = tot.sum(1)
    best = tot.argmax(1)
    quota = np.where(s > 0, tot.max(1) / np.maximum(s, 1e-20), 0)
    ar = np.bincount(reg, weights=area, minlength=nr)
    ok = (quota >= netto) & (ar <= max_quota * area.sum()) & (s > 0)
    return np.where(ok, best, -1), quota


def regionalizza(m, A, B, lung, lab, sic, voti_tot, visto, ammessi=None, non_visto=255, soglie=None, ammesso_regione=0.5):
    """La proposta per regioni: dove una regione ha un vincitore netto, tutti i suoi triangoli visti prendono quel tipo
    (se lì è ammesso) e la sicurezza diventa la quota del vincitore. Torna (lab, sic, regioni, quante cambiate)."""
    V = m.v.astype(np.float64)
    col = lab_di(colore_triangoli(m))
    s = soglie or {}
    reg1, area, rid, reg0 = regioni(V, m.t, A, B, lung, col, s.get('solco_max', 0.35), s.get('colore_max', 18.0),
                                    s.get('minimo', 0.002), lab, s.get('solco_debole'), s.get('colore_debole'),
                                    s.get('grande'), s.get('livelli', ()), ridivise=True)
    vp = voti_tot / np.maximum(visto, 1)[:, None]
    # 1) come la 0.7.0: le regioni intere con un vincitore netto prendono il suo nome
    rt0, q0 = nome_alle_regioni(reg0, area, vp, visto, s.get('netto', 0.5), s.get('max_quota', 0.5))
    nominata = rt0[reg0] >= 0
    # 2) dentro le regioni grandi rimaste senza nome, i pezzi della ridivisione: cambiano solo i triangoli incerti
    # («da classificare» o sicurezza bassa) e solo con un voto più netto (24/12: lasciate libere facevano diventare
    # mantello elmi e maschere; applicate anche alle regioni già nominate rompevano il torace di Osskaroth)
    rt1, q1 = nome_alle_regioni(reg1, area, vp, visto, s.get('netto', 0.5), s.get('max_quota', 0.5))
    incerto = (lab == voti_tot.shape[1] - 1) | (sic < s.get('sicurezza_incerta', 60))
    usa1 = ~nominata & rid & incerto & (rt1[reg1] >= 0) & (q1[reg1] >= s.get('netto_ridivise', 0.7))
    reg = np.where(nominata, reg0, reg1 + reg0.max() + 1)
    rt = np.r_[rt0, rt1]
    quota = np.r_[q0, q1]
    nuovo = np.where(nominata | usa1, rt[reg], -1)
    w = (nuovo >= 0) & (lab != non_visto)
    if ammessi is not None:
        # il vincitore deve essere ammesso su almeno metà della regione (ammesso_regione): allora vale per tutta (niente tagli dritti
        # dove una soglia di posizione passa in mezzo a un pezzo); «da classificare» (indice K) è sempre ammesso
        K = ammessi.shape[1]
        ok = np.ones(len(lab), bool)
        pezzo = (nuovo >= 0) & (nuovo < K)
        ok[pezzo] = ammessi[np.where(pezzo)[0], nuovo[pezzo]]
        quota_ok = np.bincount(reg, weights=area * ok, minlength=len(rt)) / np.maximum(np.bincount(reg, weights=area, minlength=len(rt)), 1e-20)
        w &= quota_ok[reg] >= ammesso_regione
    lab2, sic2 = lab.copy(), sic.copy()
    cambia = w & (lab2 != nuovo)
    lab2[w] = nuovo[w]
    sic2[w] = np.round(100 * quota[reg][w])
    return lab2, sic2, int(len(np.unique(reg))), int(cambia.sum())
