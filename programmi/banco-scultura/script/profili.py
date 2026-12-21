import numpy as np, sys
for f in sys.argv[1:]:
    v=np.load(f) if f.endswith('.npy') else np.load(f)['v']
    out=[]
    for z in [0.75,0.83,0.87,0.91,0.99,1.07,1.15,1.23,1.31]:
        s=v[abs(v[:,2]-z)<0.006]; t=s[abs(s[:,0])<(0.205 if z<0.97 else 0.165)]
        c=t[abs(t[:,0])<0.12]
        out.append(f'{z:.2f}: x{t[:,0].max():.3f} f{c[:,1].min():.3f} b{c[:,1].max():.3f}')
    print(f); print('  '+' | '.join(out))
