// LE AZIONI DEL BANCO (porta unica fra la pagina e il programma): quelle del fascicolo vengono dalla base comune
// (banco.apri, banco.elenco, banco.catena, banco.leggi, banco.salva, banco.approva, banco.restituisci); qui si aggiungono
// quelle del ponte col cantiere, lo scheletro ritoccato, le zone del colore, le famiglie, le pieghe e le bambole di riferimento. Ogni dato in ingresso si controlla prima di toccare il disco.
import { azioniFascicolo, esegui as eseguiComune, oggetto, testo, type Azioni } from '../../../comune/src/azioni.ts'
import { formaCodice } from '../../../comune/src/firme.ts'
import type { Contesto } from '../../../comune/src/fascicolo.ts'
import { ARCHIVIO } from './archivio.ts'
import { esporta, importa } from './ponte.ts'
import { salvaScheletro } from '../scheletro/ritocco.ts'
import { salvaPattern, salvaPieghe, salvaZoneColore } from '../colore/zone.ts'
import { elencoRiferimenti, leggiRiferimento, scegliBambola } from '../bambola/riferimenti.ts'

const CODICE = formaCodice(ARCHIVIO.prefisso)

export const AZIONI: Azioni = {
  ...azioniFascicolo('banco', ARCHIVIO.prefisso),
  'banco.importa': (ctx, x) => { const d = oggetto(x, 'banco.importa'); return importa(ctx, { codice: testo(d, 'codice', CODICE), json: oggetto(d.json, 'json') }) },
  'banco.esporta': (ctx, x) => esporta(ctx, { codice: testo(oggetto(x, 'banco.esporta'), 'codice', CODICE) }),
  'banco.colore': (ctx, x) => { const d = oggetto(x, 'banco.colore'); return salvaZoneColore(ctx, { codice: testo(d, 'codice', CODICE), zone: d.zone }) },
  'banco.famiglie': (ctx, x) => { const d = oggetto(x, 'banco.famiglie'); return salvaPattern(ctx, { codice: testo(d, 'codice', CODICE), pattern: d.pattern }) },
  'banco.pieghe': (ctx, x) => { const d = oggetto(x, 'banco.pieghe'); return salvaPieghe(ctx, { codice: testo(d, 'codice', CODICE), pieghe: d.pieghe }) },
  'banco.scheletro': (ctx, x) => { const d = oggetto(x, 'banco.scheletro'); return salvaScheletro(ctx, { codice: testo(d, 'codice', CODICE), scheletro: d.scheletro }) },
  'banco.riferimenti': (ctx) => elencoRiferimenti(ctx),
  'banco.riferimento': (ctx, x) => leggiRiferimento(ctx, testo(oggetto(x, 'banco.riferimento'), 'rif')),
  'banco.bambola': (ctx, x) => { const d = oggetto(x, 'banco.bambola'); return scegliBambola(ctx, { codice: testo(d, 'codice', CODICE), rif: testo(d, 'rif') }) },
}

export const esegui = (ctx: Contesto, nome: string, dati?: unknown): unknown => eseguiComune(AZIONI, ctx, nome, dati)
