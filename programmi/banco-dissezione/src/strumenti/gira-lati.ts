// GIRA I LATI DEI PEZZI GIÀ SALVATI (Nico 24/12: «sinistro» è la sinistra del modello, mai di chi guarda). Le
// scansioni fatte fino al riconoscitore 0.7.0 avevano sx e dx dal lato di chi guarda: i pezzi già messi nei fascicoli
// («guanto · braccio sx») vanno girati una volta. Solo i pezzi nati dalla scansione; quelli fatti a mano restano.
//   controlla — legge e basta (anche col Banco aperto): per ogni modello dice se i pezzi sx stanno a sinistra del modello
//   applica   — solo col Banco chiuso: copia datata, poi gira i pezzi dei modelli «invertiti» con l'azione banco.colore
// Il controllo usa lo scheletro del modello (a mano, o dalle foto): senza scheletro, o con lati discordi, non si tocca.
//   node src/strumenti/gira-lati.ts "D:\Banco di Dissezione" controlla
//   node src/strumenti/gira-lati.ts "D:\Banco di Dissezione" applica [--solo <codice>]
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { basename, join } from 'node:path'
import { catena, leggi, leggiVoce } from '../../../comune/src/fascicolo.ts'
import { fileModello } from '../../../comune/src/libreria.ts'
import { copiaCheProtegge, copiaDatata } from '../../../comune/src/copie.ts'
import { contesto } from '../archivio/archivio.ts'
import { esegui } from '../archivio/azioni.ts'
import { spacchetta } from '../colore/bitset.ts'
import type { ZoneColore } from '../colore/forme.ts'
import { controllaZone, giraZone, LATI_GIRATI, type EsitoLati } from '../colore/lati.ts'
import { leggiModello, triangoliMondo } from '../modello/carica.ts'
import { bancoAperto, senzaTrame } from './taglio-tutti.ts'

export interface EsitoGiro { codice: string; nome: string; esito: EsitoLati | 'già girati' | 'senza pezzi' | string; firma?: string }

export async function controllaUno (dati: string, codice: string): Promise<EsitoGiro> {
  const ctx = contesto(dati), nome = leggi(ctx, codice).nomi[0] ?? codice
  const st = (v: string) => catena(ctx, codice).find((s) => s.voce === v)?.stato ?? 'manca'
  if (st('colore') === 'manca') return { codice, nome, esito: 'senza pezzi' }
  const z = leggiVoce(ctx, { codice, voce: 'colore' }), z0 = z.dati as ZoneColore
  if (z0.applicate?.includes(LATI_GIRATI)) return { codice, nome, esito: 'già girati' }
  const voceSk = st('scheletro') !== 'manca' ? 'scheletro' : st('scheletro_foto') !== 'manca' ? 'scheletro_foto' : null
  if (!voceSk) return { codice, nome, esito: 'senza scheletro' }
  const punti = (leggiVoce(ctx, { codice, voce: voceSk }).dati as { punti: Record<string, { xyz: [number, number, number] }> }).punti
  const f = fileModello(ctx, codice)
  if (!/\.(glb|gltf)$/i.test(f)) return { codice, nome, esito: `formato ${basename(f)} non letto dallo script` }
  const tri = triangoliMondo((await leggiModello(basename(f), senzaTrame(new Uint8Array(readFileSync(f))))).oggetto)
  if (tri.length / 9 !== z0.triangoli) return { codice, nome, esito: `pezzi per ${z0.triangoli} triangoli, modello ${tri.length / 9}: saltato` }
  return { codice, nome, esito: controllaZone(z0, tri, punti, spacchetta), firma: z.firma }
}

async function principale () {
  const [dati, cosa, ...resto] = process.argv.slice(2)
  if (!dati || !['controlla', 'applica'].includes(cosa)) { console.log('uso: node src/strumenti/gira-lati.ts <cartella dati> controlla|applica [--solo <codice>]'); process.exit(2) }
  const solo = resto.includes('--solo') ? resto[resto.indexOf('--solo') + 1] : null
  const codici = readdirSync(join(dati, 'fascicoli')).filter((c) => existsSync(join(dati, 'fascicoli', c, 'fascicolo.json')) && (!solo || c === solo))
  const esiti: EsitoGiro[] = []
  for (const codice of codici) {
    let e: EsitoGiro
    try { e = await controllaUno(dati, codice) } catch (x) { e = { codice, nome: codice, esito: `errore: ${x instanceof Error ? x.message : String(x)}` } }
    esiti.push(e); if (e.esito !== 'senza pezzi') console.log(`${e.nome} (${codice}): ${e.esito}`)
  }
  if (cosa === 'controlla') return
  const daGirare = esiti.filter((e) => e.esito === 'invertiti')
  if (!daGirare.length) { console.log('Niente da girare.'); return }
  if (await bancoAperto()) { console.log('Il Banco è aperto: chiudilo prima di applicare. Non ho toccato niente.'); process.exit(1) }
  let copia: string
  try { copia = copiaCheProtegge(await copiaDatata(dati, 'prima di girare i lati', { escludi: ['riconoscitore', 'modello', 'taglio-nel-solco'] })) } catch (x) { console.log(x instanceof Error ? x.message : String(x)); process.exit(1) }
  console.log('Copia datata (nuova, o l\'ultima se niente è cambiato):', copia)
  const ctx = contesto(dati)
  for (const e of daGirare) {
    try {
      const z = leggiVoce(ctx, { codice: e.codice, voce: 'colore' })
      if (z.firma !== e.firma) { console.log(`${e.nome}: i pezzi sono cambiati durante il controllo. Saltato.`); continue }
      const g = giraZone(z.dati as ZoneColore)
      esegui(ctx, 'banco.colore', { codice: e.codice, zone: g.zone }); console.log(`${e.nome}: girati ${g.girate} pezzi`)
    } catch (x) { console.log(`${e.nome}: errore ${x instanceof Error ? x.message : String(x)}`) }
  }
}

if (process.argv[1] && /gira-lati\.ts$/.test(process.argv[1])) await principale()
