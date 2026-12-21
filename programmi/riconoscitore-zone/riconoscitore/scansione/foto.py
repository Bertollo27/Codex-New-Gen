"""Foto per zona del modello sulla scheda video (moderngl), come foto_zone.py dello studio dei pezzi.

Per ogni zona di segmenti.json e 8 direzioni (elevazione 10°, 20° per la testa): solo i triangoli della zona,
proiezione ortografica inquadrata sulla zona (margine 1,06), colore = trama al punto più vicino × luce morbida
(0,45 + 0,65·|N·L|), fondo 235, senza trama il colore base. Insieme al colore, la foto «a numeri»: indice del
triangolo per pixel (−1 = fondo), già nell'ordine del Banco.
"""
import numpy as np

LATO = 1024
FONDO = 235

VS = """
#version 330
uniform mat4 proiezione;
in vec3 pos; in vec2 uv; in vec3 nor; in vec3 col; in int tid;
out vec2 v_uv; flat out vec3 v_nor; flat out vec3 v_col; flat out int v_tid;
void main() { gl_Position = proiezione * vec4(pos, 1.0); v_uv = uv; v_nor = nor; v_col = col; v_tid = tid; }
"""
FS = """
#version 330
uniform sampler2D trama; uniform int con_trama; uniform vec3 luce;
in vec2 v_uv; flat in vec3 v_nor; flat in vec3 v_col; flat in int v_tid;
layout(location = 0) out vec4 colore; layout(location = 1) out int numero;
void main() {
    vec3 c = con_trama == 1 ? texture(trama, v_uv).rgb : v_col;
    colore = vec4(clamp(c * (0.45 + 0.65 * abs(dot(v_nor, luce))), 0.0, 1.0), 1.0);
    numero = v_tid + 1;
}
"""

VS_FONDO = """
#version 330
void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0; gl_Position = vec4(p, 0.999, 1.0); }
"""
FS_FONDO = """
#version 330
layout(location = 0) out vec4 colore; layout(location = 1) out int numero;
void main() { colore = vec4(vec3(%d.0 / 255.0), 1.0); numero = 0; }
""" % FONDO


def matrice(az, el):
    a, e = np.radians(az), np.radians(el)
    dv = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])   # guardo da −Y a giro 0
    dx = np.array([np.cos(a), np.sin(a), 0.0])
    dy = np.cross(dx, -dv)
    return dx, dy, -dv


def dentro(z, C, H, cx0):
    """Triangoli (centri C) dentro la zona z: primo riquadro più gli «altri»."""
    s = np.zeros(len(C), bool)
    for r in [z] + z.get('altri', []):
        q = (C[:, 2] >= r['z'][0] * H) & (C[:, 2] <= r['z'][1] * H)
        if r.get('x'):
            q &= (C[:, 0] - cx0 >= r['x'][0] * H) & (C[:, 0] - cx0 <= r['x'][1] * H)
        s |= q
    return s


def viste(zone):
    return [(z['nome'], a, 20 if z['nome'] == 'testa' else 10) for z in zone for a in range(0, 360, 45)]


def contesto():
    import moderngl
    try:
        return moderngl.create_standalone_context(require=330)
    except Exception:
        return moderngl.create_standalone_context(require=330, backend='egl')


class Fotografo:
    """Carica il modello sulla scheda video una volta sola; foto(zona, az, el) → (colore h×w×3 uint8, numeri h×w int32)."""

    def __init__(self, m, zone=(), lato=LATO, ctx=None):
        self.m, self.zone, self.lato = m, {z['nome']: z for z in zone}, lato
        self.ctx = ctx or contesto()
        V, T = m.v.astype(np.float64), m.t
        N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        self.C = V[T].mean(1)
        self.H = float(m.unici[:, 2].max())
        self.cx0 = float(np.median(m.unici[:, 0]))
        self.c = (V.min(0) + V.max(0)) / 2
        nt = len(T)
        col = np.where(m.mat[:, None] >= 0, 170 / 255, m.colore)
        dati = np.zeros(nt * 3, [('pos', 'f4', 3), ('uv', 'f4', 2), ('nor', 'f4', 3), ('col', 'f4', 3), ('tid', 'i4')])
        dati['pos'] = (V[T] - self.c).reshape(-1, 3)
        dati['uv'] = m.uv.reshape(-1, 2)
        dati['nor'] = np.repeat(N, 3, 0)
        dati['col'] = np.repeat(col, 3, 0)
        dati['tid'] = np.repeat(np.arange(nt, dtype=np.int32), 3)
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.vbo = ctx.buffer(dati.tobytes())
        self.trame = []
        for im in m.trame:
            tx = ctx.texture((im.shape[1], im.shape[0]), 3, np.ascontiguousarray(im).tobytes())
            tx.filter = (ctx.NEAREST, ctx.NEAREST)
            tx.repeat_x = tx.repeat_y = True
            self.trame.append(tx)
        self.c_col = ctx.renderbuffer((lato, lato), 4)
        self.c_num = ctx.renderbuffer((lato, lato), 1, dtype='i4')
        self.prof = ctx.depth_renderbuffer((lato, lato))
        self.fbo = ctx.framebuffer([self.c_col, self.c_num], self.prof)
        self.sel = {}
        pf = ctx.program(vertex_shader=VS_FONDO, fragment_shader=FS_FONDO)
        self.fondo_prog = pf
        self.fondo = ctx.vertex_array(pf, [])

    def triangoli(self, zona):
        if zona not in self.sel:
            self.sel[zona] = np.where(dentro(self.zone[zona], self.C, self.H, self.cx0))[0]
        return self.sel[zona]

    def foto(self, zona, az, el):
        return self.foto_di(self.triangoli(zona), az, el)

    def foto_di(self, ids, az, el):
        """Foto dei soli triangoli `ids`, inquadrati su di loro."""
        m, ctx, L = self.m, self.ctx, self.lato
        if len(ids) == 0:
            return None, None
        dx, dy, fw = matrice(az, el)
        U = np.unique(m.t[ids])
        Q = m.v[U].astype(np.float64) - self.c
        X, Y, Z = Q @ dx, Q @ dy, Q @ fw
        lato = max(Y.max() - Y.min(), X.max() - X.min()) * 1.06
        cx, cy = (X.max() + X.min()) / 2, (Y.max() + Y.min()) / 2
        prof = np.abs(self.m.v.astype(np.float64) - self.c).max() * 2 + 1e-6
        # spazio della foto: x a destra, y in alto, z verso la camera (fw); clip in [−1, 1]
        P = np.eye(4)
        P[0, :3], P[0, 3] = dx * 2 / lato, -cx * 2 / lato
        P[1, :3], P[1, 3] = dy * 2 / lato, -cy * 2 / lato
        P[2, :3] = -fw / prof
        self.prog['proiezione'].write(P.T.astype('f4').tobytes())
        lv = -fw * 0.8 + np.array([0, 0, 0.6])
        self.prog['luce'].value = tuple(lv / np.linalg.norm(lv))
        self.fbo.use()
        ctx.viewport = (0, 0, L, L)
        ctx.enable(ctx.DEPTH_TEST)
        ctx.disable(ctx.CULL_FACE)
        self.fbo.clear(depth=1.0)
        # fondo: un rettangolo a tutto schermo (glClear non è sicuro sul buffer a numeri interi)
        ctx.disable(ctx.DEPTH_TEST)
        self.fondo.render(mode=self.ctx.TRIANGLES, vertices=3)
        ctx.enable(ctx.DEPTH_TEST)
        mat = m.mat[ids]
        for k in np.unique(mat):
            sub = ids[mat == k]
            ind = ctx.buffer((sub[:, None] * 3 + np.arange(3)).astype(np.int32).ravel().tobytes())
            vao = ctx.vertex_array(self.prog, [(self.vbo, '3f 2f 3f 3f 1i', 'pos', 'uv', 'nor', 'col', 'tid')], ind, 4)
            if k >= 0:
                self.trame[k].use(0)
                self.prog['trama'].value = 0
            self.prog['con_trama'].value = int(k >= 0)
            vao.render()
            vao.release()
            ind.release()
        col = np.frombuffer(self.fbo.read(components=3, attachment=0), np.uint8).reshape(L, L, 3)[::-1]
        num = np.frombuffer(self.fbo.read(components=1, attachment=1, dtype='i4'), np.int32).reshape(L, L)[::-1]
        return col.copy(), num - 1

    def libera(self):
        for o in [*self.trame, self.vbo, self.prog, self.fondo, self.fondo_prog, self.fbo, self.c_col, self.c_num, self.prof]:
            o.release()
        self.ctx.release()
