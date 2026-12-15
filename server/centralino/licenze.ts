// LICENZE AMMESSE E CREDITI (regola B12): passano solo CC0, pubblico dominio, CC BY 2.5, 3.0 e 4.0 (la 2.5 ammessa da Nico il 15/12/2026), perché il
// programma si deve poter vendere. Ogni servizio scrive la licenza a modo suo (indirizzo, sigla, nome): qui si
// riconosce una volta sola, e ciò che non si riconosce si scarta. Il credito si scrive qui, uguale per tutti.

import type { Licenza } from '../../condiviso/tipi.ts'

export const URL_LICENZA: Record<Licenza, string> = {
  'CC0': 'https://creativecommons.org/publicdomain/zero/1.0/',
  'Pubblico dominio': 'https://creativecommons.org/publicdomain/mark/1.0/',
  'CC BY 2.5': 'https://creativecommons.org/licenses/by/2.5/',
  'CC BY 3.0': 'https://creativecommons.org/licenses/by/3.0/',
  'CC BY 4.0': 'https://creativecommons.org/licenses/by/4.0/',
}

/** Riconosce una licenza ammessa da come la scrive il servizio (indirizzo creativecommons.org, sigla Openverse
 *  con versione, nome Freesound); null se non è ammessa o non si capisce. */
export function licenzaAmmessa(scritta: string, versione = ''): Licenza | null {
  const s = scritta.trim().toLowerCase()
  const u = /creativecommons\.org\/(publicdomain\/(zero|mark)|licenses\/([a-z-]+))\/(\d\.\d)/.exec(s)
  if (u) {
    if (u[2] === 'zero') return 'CC0'
    if (u[2] === 'mark') return 'Pubblico dominio'
    return u[3] === 'by' ? perVersione(u[4]) : null
  }
  if (s === 'cc0' || s === 'creative commons 0' || /^(cc0|creative commons zero)\b/.test(s)) return 'CC0'
  // per esteso, come lo scrivono le raccolte di spartiti: «Creative Commons Attribution 4.0», «CC BY 3.0» (non -SA, -NC, -ND)
  const esteso = /^(?:creative commons attribution|cc[ -]by)[ -](\d\.\d)\b/.exec(s)
  if (esteso) return perVersione(esteso[1])
  if (s === 'pdm' || s === 'public domain' || s === 'pubblico dominio') return 'Pubblico dominio'
  if (s === 'by' || s === 'attribution') return perVersione(versione)
  return null
}

const perVersione = (v: string): Licenza | null => v.startsWith('4') ? 'CC BY 4.0' : v.startsWith('3') ? 'CC BY 3.0' : v === '2.5' ? 'CC BY 2.5' : null

/** Il credito, pronto da mettere nei crediti del programma o accanto all'asset. */
export function credito(r: { titolo: string; autore: string; licenza: Licenza; fonte: string }, servizio: string): string {
  const l = r.licenza.startsWith('CC BY') ? `${r.licenza} (${URL_LICENZA[r.licenza]})` : r.licenza
  return `«${r.titolo}» di ${r.autore || 'autore sconosciuto'}, ${l}, da ${servizio}: ${r.fonte}`
}
