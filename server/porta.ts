// LA PORTA DEI CANTIERI (Nico 16/12/2026, docs/cantieri.md). Un modulo in moduli/<nome>/ entra nel core solo da qui (e
// dai tipi di condiviso/): chiama le azioni del catalogo per nome, manda e ascolta gli eventi, fa i codici fissi coi
// prefissi dell'elenco unico (condiviso/prefissi.json). Così il core può cambiare dentro senza rompere i cantieri;
// test/cantieri.test.ts controlla che nessun modulo prenda altro.

import { esegui } from './azioni/indice.ts'
import type { Contesto } from './azioni/catalogo.ts'

export { Errore, type Contesto } from './azioni/catalogo.ts'
export { annuncia, ascolta, dichiaraEvento } from './nucleo/eventi.ts'
export { nuovoCodice } from './nucleo/codici.ts'
// I motori nati nel capannone (moduli/capannone/, Nico 17/12/2026) si iscrivono al nucleo come quelli del core: albero di
// regole e profili; le regole le leggono dal catalogo (motore.regole), il tempo lo sentono con l'evento tempo.passato.avanti.
export { registraMotore, type Motore } from './nucleo/motori.ts'

/** Esegue un'azione del catalogo per nome, come farebbe una pagina. */
export function chiama<T = unknown>(ctx: Contesto, nome: string, dati?: unknown): T {
  return esegui(ctx, nome, dati) as T
}
