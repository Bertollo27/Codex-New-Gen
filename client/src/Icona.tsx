// Un'icona della legenda nel suo formato: cerchio bianco, disegno scuro, perimetro neutro. Se l'icona rappresenta un
// valore (matrioska) e si sa da che livello viene, il perimetro prende il colore del livello.

import { icona } from './icone.ts'
import type { LivelloMatrioska } from '../../condiviso/tipi.ts'

export function Icona({ codice, livello, titolo }: { codice: string; livello?: LivelloMatrioska; titolo?: string }) {
  const i = icona(codice)
  if (!i) return null
  const cls = `ng-ico${i.matrioska && livello ? ' ' + livello : ''}`
  return <span className={cls} title={titolo ?? i.nome} role="img" aria-label={titolo ?? i.nome}>
    <svg viewBox="0 0 512 512" fill="currentColor" aria-hidden="true" dangerouslySetInnerHTML={{ __html: i.svg }} />
  </span>
}
