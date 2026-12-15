import math, os
# Disegna le tre proposte del logo NG (sigillo di ceralacca) come SVG in questa cartella.
# Uso: python strumenti/logo/disegna.py   poi   node strumenti/logo/icona.mjs <lettera>
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
os.makedirs(OUT, exist_ok=True)
def bordo(cx=128, cy=128, r=104, n=22, amp=1.6, seme=0.0):
    pts=[]
    for i in range(n):
        a=i/n*2*math.pi
        rr=r+ (math.sin(i*2.7+seme)*4.2+math.cos(i*5.3+seme)*2.8)*amp
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    # bordo morbido: curve fra i punti medi, come una goccia di cera schiacciata
    m=[((pts[i][0]+pts[(i+1)%n][0])/2,(pts[i][1]+pts[(i+1)%n][1])/2) for i in range(n)]
    d=f"M{m[-1][0]:.1f} {m[-1][1]:.1f} "+' '.join(f"Q{pts[i][0]:.1f} {pts[i][1]:.1f} {m[i][0]:.1f} {m[i][1]:.1f}" for i in range(n))+' Z'
    return d
DEFS='''<defs>
<radialGradient id="cera" cx="38%" cy="32%" r="78%"><stop offset="0" stop-color="#cf4a40"/><stop offset=".55" stop-color="#8f1f1a"/><stop offset="1" stop-color="#560f0c"/></radialGradient>
<radialGradient id="incavo" cx="55%" cy="60%" r="70%"><stop offset="0" stop-color="#9a2620"/><stop offset="1" stop-color="#6e1612"/></radialGradient>
<linearGradient id="oro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6dc9a"/><stop offset=".5" stop-color="#d8b25a"/><stop offset="1" stop-color="#a77a2c"/></linearGradient>
<linearGradient id="nastro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f4f6e"/><stop offset="1" stop-color="#1b3049"/></linearGradient>
<filter id="ombra" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="2" dy="5" stdDeviation="4" flood-color="#2a0806" flood-opacity=".5"/></filter>
</defs>'''
FONT="font-family=\"'Cinzel','Trajan Pro','Georgia','DejaVu Serif',serif\" font-weight=\"700\""
def ng_inciso(size=96, y=160, colore='#f0cfa8'):
    # lettere impresse: ombra scura sopra-sinistra, luce sotto-destra
    t=f'text-anchor="middle" {FONT} font-size="{size}" letter-spacing="-2"'
    return (f'<text x="126" y="{y-2}" {t} fill="#3e0907" opacity=".85">NG</text>'
            f'<text x="130" y="{y+2}" {t} fill="#e2786c" opacity=".55">NG</text>'
            f'<text x="128" y="{y}" {t} fill="{colore}">NG</text>')
def svg(corpo): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">{DEFS}{corpo}</svg>'

# A — Sigillo inciso: la cera dell'interfaccia con NG impresso e anello di perline
perle=''.join(f'<circle cx="{128+80*math.cos(i/24*2*math.pi):.1f}" cy="{128+80*math.sin(i/24*2*math.pi):.1f}" r="2.6" fill="#5e1310"/>' for i in range(24))
A=svg(f'''<g filter="url(#ombra)"><path d="{bordo()}" fill="url(#cera)" stroke="#4a0c0a" stroke-width="2.5" stroke-linejoin="round"/></g>
<circle cx="128" cy="128" r="72" fill="url(#incavo)" stroke="#5e1310" stroke-width="4"/>
<circle cx="127" cy="127" r="72" fill="none" stroke="#e2786c" stroke-width="1.4" stroke-opacity=".5"/>
{perle}{ng_inciso(76,155)}''')

# B — Sigillo col nastro: due code di nastro sotto la cera, NG d'oro
B=svg(f'''<path d="M96 170 L64 246 L84 234 L98 252 L124 182 Z" fill="url(#nastro)" stroke="#12233a" stroke-width="2"/>
<path d="M160 170 L192 246 L172 234 L158 252 L132 182 Z" fill="url(#nastro)" stroke="#12233a" stroke-width="2"/>
<g filter="url(#ombra)"><path d="{bordo(128,118,98,40,1.1,1.3)}" fill="url(#cera)" stroke="#4a0c0a" stroke-width="2.5" stroke-linejoin="round"/></g>
<circle cx="128" cy="118" r="70" fill="none" stroke="#5e1310" stroke-width="4"/>
<circle cx="127" cy="117" r="70" fill="none" stroke="#e2786c" stroke-width="1.4" stroke-opacity=".5"/>
<text x="128" y="148" text-anchor="middle" {FONT} font-size="82" letter-spacing="-2" fill="#3e0907" opacity=".7" transform="translate(-2 -2)">NG</text>
<text x="128" y="148" text-anchor="middle" {FONT} font-size="82" letter-spacing="-2" fill="url(#oro)" stroke="#6b4a14" stroke-width="1.2">NG</text>''')

# C — Sigillo a bussola: rosa dei venti a rilievo dietro NG (eredità della bussola del Codex di prima)
def punta(a, lungo, largo):
    ax,ay=128+lungo*math.cos(a),128+lungo*math.sin(a)
    l1=(128+largo*math.cos(a-math.pi/2),128+largo*math.sin(a-math.pi/2)); l2=(128+largo*math.cos(a+math.pi/2),128+largo*math.sin(a+math.pi/2))
    return f'M{l1[0]:.1f} {l1[1]:.1f} L{ax:.1f} {ay:.1f} L{l2[0]:.1f} {l2[1]:.1f} Z'
rosa=''.join(f'<path d="{punta(i*math.pi/2-math.pi/2,88,14)}" fill="#c2463c" stroke="#4a0c0a" stroke-width="2"/>' for i in range(4))
rosa+=''.join(f'<path d="{punta(i*math.pi/2-math.pi/4,62,10)}" fill="#6e1612" stroke="#4a0c0a" stroke-width="1.6"/>' for i in range(4))
C=svg(f'''<g filter="url(#ombra)"><path d="{bordo(128,128,106,44,1.2,2.1)}" fill="url(#cera)" stroke="#4a0c0a" stroke-width="2.5" stroke-linejoin="round"/></g>
{rosa}
<circle cx="128" cy="128" r="50" fill="url(#incavo)" stroke="#5e1310" stroke-width="3.5"/>
<circle cx="127" cy="127" r="50" fill="none" stroke="#e2786c" stroke-width="1.2" stroke-opacity=".5"/>
<text x="128" y="147" text-anchor="middle" {FONT} font-size="54" letter-spacing="-1" fill="#3e0907" opacity=".8" transform="translate(-1.5 -1.5)">NG</text>
<text x="128" y="147" text-anchor="middle" {FONT} font-size="54" letter-spacing="-1" fill="url(#oro)" stroke="#6b4a14" stroke-width="1">NG</text>''')
for n,s in (('A',A),('B',B),('C',C)): open(OUT+f'logo-{n}.svg','w').write(s)
print('ok')
