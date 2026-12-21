# Cursori morfologici della pelle (Nico 19/12 20:29-20:31): cursori di base per zona + ricette composte.
# Dati MakeHuman CC0 (makehumancommunity, solo i file dei target). Uso: MH=/tmp/mh python3 -I prepara_cursori.py <uscita.json>
import json, os, sys, numpy as np
MH = os.environ.get('MH', '/tmp/mh')
def trova(n):
    for d in (MH, MH + '/t2'):  # nel cloud i file stanno in due cartelle
        if os.path.exists(f'{d}/{n}.target'): return f'{d}/{n}.target'
    raise FileNotFoundError(n)
V, faces, cur = [], [], None
for line in open(f'{MH}/base.obj'):
    if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith('g '): cur = line.split()[1]
    elif line.startswith('f ') and cur == 'body': faces.append([int(p.split('/')[0]) - 1 for p in line.split()[1:]])
V = np.array(V) * 0.1
def T(n):
    D = np.zeros_like(V)
    for line in open(trova(n)):
        if line[0] in '#\n': continue
        s = line.split(); D[int(s[0])] = [float(x) * 0.1 for x in s[1:4]]
    return D
etn = lambda s, a: sum(T(f'{r}-{s}-{a}') for r in ('african', 'asian', 'caucasian')) / 3
uni = lambda m, w, s='female', a='young': T(f'universal-{s}-{a}-{m}muscle-{w}weight')
Tavg = uni('average', 'average'); base = V + etn('female', 'young') + Tavg
f4 = 'female-young-averagemuscle-averageweight'
CUR = {  # nome: (meno, più)
 'grasso': (uni('average', 'min') - Tavg, uni('average', 'max') - Tavg),
 'muscolo': (uni('min', 'average') - Tavg, uni('max', 'average') - Tavg),
 'seno': (T(f'{f4}-mincup-averagefirmness'), T(f'{f4}-maxcup-averagefirmness')),
 'altezza': (T(f'{f4}-minheight'), T(f'{f4}-maxheight')),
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
usati = np.unique(np.concatenate([np.array(f) for f in faces])); nuovo = -np.ones(len(V), int); nuovo[usati] = np.arange(len(usati))
out = {'fonte': 'MakeHuman 1.1, target CC0 (makehumancommunity); femmina giovane media, tre etnie in parti uguali',
 'unita': 'metri, Y su (glTF)', 'v': np.round(base[usati], 5).tolist(), 'f': [[int(nuovo[k]) for k in f] for f in faces],
 'cursori': {}, 'ricette': RIC, 'tetto': 1.5}
for k, (m, p) in CUR.items():
    e = {}
    for lato, D in (('meno', m), ('piu', p)):
        if D is None: continue
        D = D[usati]; i = np.nonzero(np.abs(D).sum(1) > 1e-6)[0]
        e[lato] = {'i': i.tolist(), 'd': np.round(D[i], 5).tolist()}
    out['cursori'][k] = e
json.dump(out, open(sys.argv[1], 'w'), separators=(',', ':'))
print(len(usati), len(CUR), {k: [len(v[l]['i']) for l in v] for k, v in out['cursori'].items()})
