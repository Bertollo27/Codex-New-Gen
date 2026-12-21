# unisce i pezzi in un solo npz colorato (per le foto): muscoli rosso-anatomico a tinte alternate, tendini e ossa chiari
import numpy as np, sys
d = np.load(sys.argv[1]); out = sys.argv[2]; modo = sys.argv[3] if len(sys.argv) > 3 else 'anatomico'
nomi = list(d['nomi']); gruppi = list(d['gruppi'])
PAST = ['#f07a8a', '#9a6fd6', '#c9a6ec', '#f4b06a', '#6fcfc0', '#f39ac0', '#b48be6']
hx = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
grs = sorted(set(gruppi)); vs = []; fs = []; cs = []; off = 0
# colori a grafo: due pezzi che si toccano non hanno mai la stessa tinta
ep = list(d['etich_pezzi']); vicini = {k: set() for k in range(len(nomi))}
for a, b in d['adiacenze']:
    if a in ep and b in ep: vicini[ep.index(a)].add(ep.index(b)); vicini[ep.index(b)].add(ep.index(a))
col_i = {}
for i in sorted(range(len(nomi)), key=lambda i: -len(vicini[i])):
    usati = {col_i[j] for j in vicini[i] if j in col_i}
    col_i[i] = next(c for c in range(20) if c not in usati)
for i, (n, g) in enumerate(zip(nomi, gruppi)):
    v = d[f'v{i}']; f = d[f'f{i}']
    if modo == 'anatomico':
        if g in ('tend', 'osso'): c = hx('#efe6d2')
        elif g == 'pelle': c = hx('#e2c6a8')
        elif g == 'seno': c = hx('#e9a48f')
        else: c = hx('#b8473f') * (1.0, 0.86, 0.93, 0.8, 1.06)[col_i[i] % 5]
    else:
        c = hx('#e2c6a8') if g == 'pelle' else hx(PAST[col_i[i] % len(PAST)])
    cc = np.tile(c, (len(v), 1))
    if modo == 'anatomico' and g not in ('tend', 'osso', 'pelle', 'seno'):
        r = d[f'r{i}']; cc = cc * (0.94 + 0.06 * np.sin(r / 0.0035 * 2 * np.pi))[:, None]   # righe delle fibre ogni 3,5 mm
    vs.append(v); fs.append(f + off); cs.append(cc); off += len(v)
vs.append(d['fondo_v']); fs.append(d['fondo_f'] + off); cs.append(np.tile(hx('#5a2a26'), (len(d['fondo_v']), 1)))
np.savez(out, v=np.concatenate(vs), f=np.concatenate(fs), col=np.concatenate(cs))
