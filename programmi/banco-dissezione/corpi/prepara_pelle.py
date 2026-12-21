# Pelle anatomica per la bambola del Banco (Nico 19/12 19:56: «MakeHuman + nostri muscoli»).
# Da MakeHuman (CC0, solo dati): corpo femmina giovane medio + manopole (muscolo, grasso, seno) come differenze,
# pesi delle ossa MakeHuman raccolti sui pezzi della bambola, punti dello scheletro coi nostri nomi.
# Uso: MH=/tmp/mh python3 prepara_pelle.py <uscita.json>
import json, os, sys, base64, numpy as np
MH = os.environ.get('MH', '/tmp/mh')
def tgt(n):
    idx, d = [], []
    for line in open(f'{MH}/{n}.target'):
        if line[0] in '#\n': continue
        s = line.split(); idx.append(int(s[0])); d.append([float(x) for x in s[1:4]])
    return np.array(idx, int), np.array(d).reshape(-1, 3) * 0.1
V = []; faces = []; cur = None
for line in open(f'{MH}/base.obj'):
    if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith('g '): cur = line.split()[1]
    elif line.startswith('f ') and cur == 'body': faces.append([int(p.split('/')[0]) - 1 for p in line.split()[1:]])
V = np.array(V) * 0.1
def piena(n):
    i, d = tgt(n); D = np.zeros_like(V); D[i] = d; return D
base = V + sum(piena(f'{r}-female-young') for r in ['african', 'asian', 'caucasian']) / 3 + piena('universal-female-young-averagemuscle-averageweight')
# cursori di base (Nico 19/12 21:18: la pelle si adatta al modello coi cursori): stessi dati di cursori/prepara_cursori.py
def trova_t2(n):
    for d in (MH, MH + '/t2'):
        if os.path.exists(f'{d}/{n}.target'): return d
    raise FileNotFoundError(n)
def T(n):
    D = np.zeros_like(V); 
    for line in open(f'{trova_t2(n)}/{n}.target'):
        if line[0] in '#\n': continue
        s = line.split(); D[int(s[0])] = [float(x) * 0.1 for x in s[1:4]]
    return D
etn = lambda s, a: sum(T(f'{r}-{s}-{a}') for r in ('african', 'asian', 'caucasian')) / 3
uni = lambda m, w, s='female', a='young': T(f'universal-{s}-{a}-{m}muscle-{w}weight')
Tavg = uni('average', 'average'); f4 = 'female-young-averagemuscle-averageweight'
CUR = {'grasso': (uni('average', 'min') - Tavg, uni('average', 'max') - Tavg), 'muscolo': (uni('min', 'average') - Tavg, uni('max', 'average') - Tavg),
 'seno': (T(f'{f4}-mincup-averagefirmness'), T(f'{f4}-maxcup-averagefirmness')), 'altezza': (T(f'{f4}-minheight'), T(f'{f4}-maxheight')),
 'proporzioni': (T(f'{f4}-uncommonproportions'), T(f'{f4}-idealproportions')),
 'maschile': (None, etn('male', 'young') + uni('average', 'average', 'male') - etn('female', 'young') - Tavg),
 'eta': (None, etn('female', 'old') + uni('average', 'average', 'female', 'old') - etn('female', 'young') - Tavg)}
coppie = {'pancia': 'stomach-pregnant', 'vita': 'measure-waist-circ', 'fianchi': 'measure-hips-circ', 'glutei': 'buttocks-volume',
 'torace_largo': 'torso-scale-horiz', 'torace_V': 'torso-vshape', 'torace_profondo': 'torso-scale-depth', 'busto': 'measure-bust-circ',
 'spalle': 'measure-shoulder-dist', 'collo': 'measure-neck-circ', 'collo_lungo': 'neck-scale-vert', 'braccio': 'measure-upperarm-circ',
 'braccio_lungo': 'measure-upperarm-length', 'avambraccio_lungo': 'measure-lowerarm-length', 'coscia': 'measure-thigh-circ',
 'polpaccio': 'measure-calf-circ', 'coscia_lunga': 'measure-upperleg-height', 'gamba_lunga': 'measure-lowerleg-height',
 'testa_larga': 'head-scale-horiz', 'testa_alta': 'head-scale-vert'}
for k, n in coppie.items(): CUR[k] = (T(n + '-decr'), T(n + '-incr'))
RIC = {
 'Muscolosa': {'muscolo': .8, 'spalle': .5, 'torace_V': .6, 'braccio': .5, 'coscia': .4, 'polpaccio': .4, 'collo': .5, 'grasso': -.3, 'pancia': -.3, 'vita': -.1},
 'Formosa': {'seno': .8, 'fianchi': .7, 'glutei': .7, 'coscia': .3, 'busto': .3, 'vita': -.4, 'pancia': -.1},
 'Slanciata': {'altezza': .1, 'coscia_lunga': .35, 'gamba_lunga': .35, 'collo_lungo': .4, 'grasso': -.3, 'vita': -.2, 'spalle': -.1},
 'Illustrazione': {'proporzioni': 1, 'coscia_lunga': .4, 'gamba_lunga': .4, 'vita': -.5, 'seno': .3, 'fianchi': .3, 'collo_lungo': .3, 'testa_larga': -.2},
 'Tozza': {'altezza': -.6, 'grasso': .4, 'torace_largo': .5, 'spalle': .3, 'coscia_lunga': -.4, 'gamba_lunga': -.4, 'collo': .4, 'collo_lungo': -.5, 'testa_larga': .2}}
morf = {}
for k, (m, p) in CUR.items():
    if m is not None: morf[k + '_meno'] = m
    morf[k + '_piu'] = p
# solo i vertici del corpo, rinumerati; quadrati → triangoli
usati = np.unique(np.concatenate([np.array(f) for f in faces])); nuovo = -np.ones(len(V), int); nuovo[usati] = np.arange(len(usati))
tri = []
for f in faces:
    g = [nuovo[k] for k in f]; tri += [g[0], g[1], g[2]] + ([g[0], g[2], g[3]] if len(g) == 4 else [])
# scheletro MakeHuman e pesi raccolti sui pezzi della bambola (lato: .L = +X = sinistra del personaggio = _S)
sk = json.load(open(f'{MH}/default.mhskel')); W = json.load(open(f'{MH}/default_weights.mhw'))['weights']
jp = lambda j: base[sk['joints'][j]].mean(0)
testa_e = ('testa',)
def gruppo(b):
    s = '_S' if b.endswith('.L') else '_D' if b.endswith('.R') else ''; n = b.split('.')[0]
    if n in ('root', 'pelvis', 'spine05'): return 'bacino'
    if n in ('spine04', 'spine03'): return 'vita'
    if n in ('spine02', 'spine01', 'breast', 'clavicle', 'neck01'): return 'petto'
    if n == 'shoulder01' or n.startswith('upperarm'): return 'braccio' + s
    if n.startswith('lowerarm'): return 'avambraccio' + s
    if n in ('wrist',) or n.startswith('metacarpal') or n.startswith('finger'): return 'mano' + s
    if n.startswith('upperleg'): return 'coscia' + s
    if n.startswith('lowerleg'): return 'stinco' + s
    if n == 'foot' or n.startswith('toe'): return 'piede' + s
    return 'testa'
gruppi = sorted({gruppo(b) for b in W}); gi = {g: i for i, g in enumerate(gruppi)}
acc = np.zeros((len(V), len(gruppi)))
for b, lst in W.items():
    for v, w in lst: acc[v, gi[gruppo(b)]] += w
acc = acc[usati]; acc[acc.sum(1) == 0, gi['bacino']] = 1
top = np.argsort(-acc, 1)[:, :3]; tw = np.take_along_axis(acc, top, 1); tw /= tw.sum(1, keepdims=True)
B = base[usati]
def lato(s): return '.L' if s == '_S' else '.R'
P = {}
for s in ('_S', '_D'):
    L = lato(s)
    P['spalla' + s] = jp(sk['bones']['upperarm01' + L]['head']); P['gomito' + s] = jp(sk['bones']['lowerarm01' + L]['head']); P['polso' + s] = jp(sk['bones']['wrist' + L]['head'])
    P['anca' + s] = jp(sk['bones']['upperleg01' + L]['head']); P['ginocchio' + s] = jp(sk['bones']['lowerleg01' + L]['head']); P['caviglia' + s] = jp(sk['bones']['foot' + L]['head'])
    pied = acc[:, gi['piede' + s]] > 0.5; Pp = B[pied]; P['punta' + s] = Pp[np.argmax(Pp[:, 2])]; P['collopiede' + s] = Pp.mean(0)
tes = acc[:, gi['testa']] > 0.6; Ht = B[tes]; P['cima'] = Ht[np.argmax(Ht[:, 1])]; P['testa'] = Ht[Ht[:, 1] > P['cima'][1] - 0.24].mean(0)
mid = Ht[np.abs(Ht[:, 0]) < 0.012]; P['naso'] = mid[np.argmax(mid[:, 2])]
assert P['spalla_S'][0] > 0, 'lato: .L dovrebbe stare a +X'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
out = {'fonte': 'MakeHuman 1.1 (CC0, makehumancommunity) · femmina giovane media, tre etnie in parti uguali', 'unita': 'metri, Y su, faccia +Z',
  'n': int(len(usati)), 'v': b64(B.astype('<f4')), 'i': b64(np.array(tri, '<u4')), 'gruppi': gruppi,
  'pesi_g': b64(top.astype('<u1')), 'pesi_w': b64(tw.astype('<f4')), 'punti': {k: [round(float(x), 5) for x in v] for k, v in P.items()}, 'morf': {}, 'cursori': list(CUR), 'ricette': RIC}
for k, D in morf.items():
    D = D[usati]; m = np.abs(D).sum(1) > 1e-6; idx = np.nonzero(m)[0]
    out['morf'][k] = {'i': b64(idx.astype('<u4')), 'd': b64(D[idx].astype('<f4'))}
json.dump(out, open(sys.argv[1], 'w'))
alt = B[:, 1].max() - B[:, 1].min()
print('vertici', len(usati), 'triangoli', len(tri) // 3, 'altezza', round(alt, 3), 'gruppi', gruppi, {k: int((np.abs(D[usati]).sum(1) > 1e-6).sum()) for k, D in morf.items()})
