// LE AZIONI DEL BANCO (porta unica fra la pagina e il programma): quelle del fascicolo vengono dalla base comune
// (banco.apri, banco.elenco, banco.catena, banco.leggi, banco.salva, banco.approva, banco.restituisci); qui si aggiungono
// quelle del ponte col cantiere, le bozze del lavoro a metà, il modello a livelli per la libreria, lo scheletro ritoccato, le zone del colore, le famiglie, le pieghe, le bambole di riferimento e lo scheletro segnato a mano lo spezzato, gli strati, i gusci e la pelle. Ogni dato in ingresso si controlla prima di toccare il disco.
import { azioniFascicolo, esegui as eseguiComune, oggetto, testo, type Azioni } from '../../../comune/src/azioni.ts'
import { formaCodice } from '../../../comune/src/firme.ts'
import type { Contesto } from '../../../comune/src/fascicolo.ts'
import { ARCHIVIO } from './archivio.ts'
import { ErroreComune } from './errori.ts'
import { esporta, importa } from './ponte.ts'
import { salvaScheletro } from '../scheletro/ritocco.ts'
import { salvaPattern, salvaPieghe, salvaZoneColore } from '../colore/zone.ts'
import { salvaMisure } from '../misure/salva-misure.ts'
import { salvaSpezzato } from '../bambola/salva-spezzato.ts'
import { salvaGusci, salvaStrati } from '../strati/salva-strati.ts'
import { salvaPelle } from '../pelle/salva-pelle.ts'
import { salvaSegnato } from '../scheletro/salva-segnato.ts'
import { catena } from '../../../comune/src/fascicolo.ts'
import { leggiBozza, salvaBozza } from './bozze.ts'
import { salvaLivelli } from './livelli.ts'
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
  'banco.scheletro-segnato': (ctx, x) => {
    const d = oggetto(x, 'banco.scheletro-segnato'), codice = testo(d, 'codice', CODICE), base = d.base
    if (typeof base !== 'number' || !Number.isFinite(base)) throw new ErroreComune('Scheletro segnato: angolo non valido', 'BC-0001')
    const bambola = d.bambola == null ? null : testo(d, 'bambola', /^RIF-\d{4}-v\d{1,3}$/)
    return { ...salvaSegnato(ctx, { codice, nome: testo(d, 'nome'), base: Math.round(base), bambola, punti: d.punti }), catena: catena(ctx, codice) }
  },
  'banco.spezzato': (ctx, x) => { const d = oggetto(x, 'banco.spezzato'), codice = testo(d, 'codice', CODICE); return { ...salvaSpezzato(ctx, { codice, grossezza: d.grossezza }), catena: catena(ctx, codice) } },
  'banco.strati': (ctx, x) => { const d = oggetto(x, 'banco.strati'), codice = testo(d, 'codice', CODICE); return { voce: salvaStrati(ctx, { codice, strati: d.strati }), catena: catena(ctx, codice) } },
  'banco.gusci': (ctx, x) => { const d = oggetto(x, 'banco.gusci'), codice = testo(d, 'codice', CODICE); return { voce: salvaGusci(ctx, { codice, gusci: d.gusci }), catena: catena(ctx, codice) } },
  'banco.pelle': (ctx, x) => { const d = oggetto(x, 'banco.pelle'), codice = testo(d, 'codice', CODICE); return { voce: salvaPelle(ctx, { codice, pelle: d.pelle }), catena: catena(ctx, codice) } },
  'banco.misure': (ctx, x) => { const d = oggetto(x, 'banco.misure'); return salvaMisure(ctx, { codice: testo(d, 'codice', CODICE), misure: d.misure }) },
  'banco.livelli': (ctx, x) => { const d = oggetto(x, 'banco.livelli'); return salvaLivelli(ctx, { codice: testo(d, 'codice', CODICE), byte: d.byte, pezzi: d.pezzi }) },
  'banco.bozza': (ctx, x) => { const d = oggetto(x, 'banco.bozza'); return salvaBozza(ctx, { codice: testo(d, 'codice', CODICE), nome: d.nome, dati: d.dati }) },
  'banco.bozza-leggi': (ctx, x) => { const d = oggetto(x, 'banco.bozza-leggi'); return leggiBozza(ctx, { codice: testo(d, 'codice', CODICE), nome: d.nome }) },
  'banco.riferimenti': (ctx) => elencoRiferimenti(ctx),
  'banco.riferimento': (ctx, x) => leggiRiferimento(ctx, testo(oggetto(x, 'banco.riferimento'), 'rif')),
  'banco.bambola': (ctx, x) => { const d = oggetto(x, 'banco.bambola'); return scegliBambola(ctx, { codice: testo(d, 'codice', CODICE), rif: testo(d, 'rif') }) },
}

export const esegui = (ctx: Contesto, nome: string, dati?: unknown): unknown => eseguiComune(AZIONI, ctx, nome, dati)
