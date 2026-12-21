// Una bambola finta per le prove (niente file RIF veri nel repository: la licenza del modello di partenza è da chiarire).
import type { FileRif, Xyz } from '../src/bambola/rif.ts'

/** Una bambola finta in coordinate RIF (metri, Z su, faccia verso -Y, sinistra della figura = +X): una scatola per pezzo. */
/** Con dita = true ogni mano ha anche le dita (nocca e tre falangi, coi giunti fra le falangi), lungo -Z sotto il palmo. */
/** braccia = distanza delle braccia dal centro (0,2 m: quasi attaccate al petto; più larghe per misurare la grossezza). */
export function bambolaFinta (codice = 'RIF-0009', versione = 1, dita = false, braccia = 0.2): FileRif {
  const larghe = braccia - 0.2
  const pezzi: FileRif['pezzi'] = [], giunti: FileRif['giunti'] = []
  const scatola = (nome: string, [x, y, z]: Xyz, [a, b, c]: Xyz) => {
    const v: number[] = []; for (const i of [-1, 1]) for (const j of [-1, 1]) for (const k of [-1, 1]) v.push(x + i * a / 2, y + j * b / 2, z + k * c / 2)
    // 12 triangoli verso fuori (vertice = 4i+2j+k con i,j,k in 0/1)
    const t = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]
    const cod = `P${String(pezzi.length + 1).padStart(2, '0')}`
    pezzi.push({ codice: cod, nome, v: Buffer.from(Float32Array.from(v).buffer).toString('base64'), t: Buffer.from(Uint16Array.from(t).buffer).toString('base64') })
    return cod
  }
  const giunto = (codice: string, centro: Xyz, figlio = '') => giunti.push({ codice, padre: '', figlio, centro })
  scatola('bacino', [0, 0, 0.95], [0.3, 0.2, 0.15]); scatola('vita', [0, 0, 1.07], [0.25, 0.16, 0.1]); scatola('petto', [0, 0, 1.22], [0.32, 0.2, 0.2]); scatola('testa', [0, 0, 1.5], [0.16, 0.2, 0.22])
  giunto('G01', [0, 0, 1.02]); giunto('G04', [0, 0, 1.12]); giunto('G07', [0, 0, 1.38])
  for (const [l, s] of [['S', 1], ['D', -1]] as const) {
    scatola(`sfera_clavicola_${l}`, [s * 0.15, 0, 1.3], [0.05, 0.05, 0.05]); scatola(`spalla_${l}`, [s * (0.19 + larghe), 0, 1.3], [0.06, 0.06, 0.06])
    scatola(`braccio_${l}`, [s * (0.2 + larghe), 0, 1.18], [0.06, 0.06, 0.2]); scatola(`gomito_${l}`, [s * (0.2 + larghe), 0, 1.06], [0.05, 0.05, 0.05])
    scatola(`avambraccio_${l}`, [s * (0.2 + larghe), 0, 0.95], [0.05, 0.05, 0.18]); scatola(`sfera_polso_${l}`, [s * (0.2 + larghe), 0, 0.85], [0.04, 0.04, 0.04])
    scatola(`palmo_${l}`, [s * (0.2 + larghe), 0, 0.78], [0.03, 0.08, 0.1]); scatola(`coscia_${l}`, [s * 0.08, 0, 0.73], [0.12, 0.12, 0.34])
    scatola(`ginocchio_${l}`, [s * 0.08, 0, 0.52], [0.07, 0.07, 0.07]); scatola(`stinco_${l}`, [s * 0.08, 0, 0.3], [0.08, 0.08, 0.34])
    scatola(`piede_${l}`, [s * 0.08, -0.05, 0.04], [0.08, 0.22, 0.08])
  }
  const lati: [string, string, Xyz][] = [['G08', 'G09', [0.15, 0, 1.3]], ['G16', 'G17', [0.2, 0, 1.28]], ['G18', 'G19', [0.2, 0, 1.08]], ['G20', 'G21', [0.2, 0, 1.04]], ['G22', 'G23', [0.2, 0, 0.87]], ['G24', 'G25', [0.2, 0, 0.83]], ['G02', 'G03', [0.08, 0, 0.92]], ['G05', 'G06', [0.08, 0, 0.55]], ['G10', 'G11', [0.08, 0, 0.49]], ['G14', 'G15', [0.08, 0, 0.12]]]
  for (const [a, b, [x0, y, z]] of lati) { const x = x0 === 0.2 ? x0 + larghe : x0; giunto(a, [x, y, z]); giunto(b, [-x, y, z]) }
  if (dita) {
    let n = 80
    for (const [l, s] of [['S', 1], ['D', -1]] as const) ['pollice', 'indice', 'medio', 'anulare', 'mignolo'].forEach((d, i) => {
      const y = -0.03 + i * 0.015, x = s * (0.2 + larghe)
      scatola(`${d}_nocca_${l}`, [x, y, 0.724], [0.012, 0.012, 0.012])
      scatola(`${d}_1_${l}`, [x, y, 0.706], [0.012, 0.012, 0.02])
      giunto(`G${n++}`, [x, y, 0.692], scatola(`${d}_2_${l}`, [x, y, 0.684], [0.012, 0.012, 0.016]))
      giunto(`G${n++}`, [x, y, 0.674], scatola(`${d}_3_${l}`, [x, y, 0.666], [0.012, 0.012, 0.016]))
    })
  }
  return { codice, versione, nome: 'Bambola di prova', licenza: 'prova', altezza_m: 1.61, pezzi, giunti }
}

