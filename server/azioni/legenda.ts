// La LEGENDA DELLE ICONE (approvata da Nico il 14/12/2026, regole in docs/metodo.md): le 48 icone trasversali assolute,
// ognuna col suo codice fisso gi-XXXX. È un dato unico nel server: le pagine la leggono, non se ne fanno una propria.
// Un'icona nuova entra solo passando dalla legenda (thread della libreria di base). Disegni di game-icons.net, CC BY 3.0.

import { readFileSync } from 'node:fs'
import { registraAzione } from './catalogo.ts'
import type { IconaLegenda } from '../../condiviso/tipi.ts'

const LEGENDA = (JSON.parse(readFileSync(new URL('../legenda/icone.json', import.meta.url), 'utf8')) as { voci: IconaLegenda[] }).voci

registraAzione({ nome: 'legenda.leggi', area: 'Legenda', descrizione: 'Le icone della legenda: codice fisso, nome, gruppo, se il perimetro segue la matrioska, disegno', esegui: () => LEGENDA })
