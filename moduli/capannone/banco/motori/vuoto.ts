// IL MOTORE VUOTO: non fa niente di suo. Serve a misurare quanto costa il giro da solo (tempo del core + banco), così
// il costo di ogni motore vero si legge come differenza. Ha una sonda di coerenza: gli scatti arrivano in fila.

import type { MotoreBanco, Scatto } from '../motore.ts'

export function motoreVuoto(): MotoreBanco {
  let ultimo: Scatto | null = null
  let buco: string | null = null
  return {
    id: 'vuoto', nome: 'Motore vuoto',
    prepara() { ultimo = null; buco = null },
    scatto(_ctx, s) {
      if (ultimo && (s.numero !== ultimo.numero + 1 || s.da !== ultimo.a)) buco = `scatto ${s.numero} non segue il ${ultimo.numero}`
      ultimo = s
    },
    sonde: () => [{ id: 'in-fila', famiglia: 'coerenza', controlla: () => buco }],
    stato: () => (ultimo ? `${ultimo.numero}@${ultimo.a}` : '-'),
  }
}
