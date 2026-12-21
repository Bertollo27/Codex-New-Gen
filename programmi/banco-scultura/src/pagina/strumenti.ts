// GLI STRUMENTI E I LORO PANNELLI (regola di Nico 21/12 06:58): ogni strumento ha le sue impostazioni, che si aprono
// solo quando lo scegli e si ricordano in questa finestra. Stessi nomi e misure della Bottega di pittura: raggio in cm,
// forza 0..1, profilo morbido/netto/a punta, simmetria.
import { S, $, esc, copia } from './stato.ts'

type Campo = [string, string, 'cursore', number, number, number, string] | [string, string, 'spunta'] | [string, string, 'scelta', [string, string][]]
type Valori = Record<string, number | string | boolean>

const PROFILO: Campo = ['profilo', 'Profilo', 'scelta', [['morbido', 'Morbido'], ['netto', 'Netto'], ['lineare', 'A punta']]]
const RAGGIO: Campo = ['raggio', 'Raggio', 'cursore', 0.5, 10, 0.5, ' cm'], FORZA: Campo = ['forza', 'Forza', 'cursore', 0.05, 1, 0.05, ''], SIMM: Campo = ['simm', 'Simmetria (anche sull\'altro lato)', 'spunta']
const FAMIGLIA: Campo = ['famiglia', 'Vale per tutta la famiglia (es. tutti gli addominali)', 'spunta']

export const CAMPI: Record<string, Campo[]> = {
  scegli: [['maniglie', 'Mostra le maniglie', 'spunta'], ['colori', 'Colori delle masse', 'spunta']],
  gonfia: [RAGGIO, FORZA, PROFILO, SIMM], sgonfia: [RAGGIO, FORZA, PROFILO, SIMM],
  argilla: [RAGGIO, FORZA, ['spessore', 'Strato', 'cursore', 1, 8, 0.5, ' mm'], PROFILO, SIMM],
  stendi: [RAGGIO, FORZA, PROFILO, SIMM],
  amalgama: [RAGGIO, FORZA, ['giri', 'Passate', 'cursore', 1, 5, 1, ''], PROFILO, SIMM],
  strato: [RAGGIO, FORZA, ['spessore', 'Spessore', 'cursore', 1, 10, 0.5, ' mm'], PROFILO, SIMM],
  appiattisci: [RAGGIO, FORZA, PROFILO, SIMM],
  taglio: [RAGGIO, FORZA, ['prof', 'Profondità', 'cursore', 0, 10, 0.5, ' mm'], PROFILO, SIMM],
  spigolo: [RAGGIO, FORZA, ['pizzico', 'Pizzico', 'cursore', 5, 60, 5, ' %'], SIMM],
  solco: [RAGGIO, FORZA, ['larghezza', 'Larghezza', 'cursore', 15, 90, 5, ' %'], SIMM],
  liscia: [RAGGIO, FORZA, ['giri', 'Passate', 'cursore', 1, 5, 1, ''], SIMM],
  tira: [RAGGIO, PROFILO, SIMM],
  proboscide: [['raggio', 'Spessore alla base', 'cursore', 0.5, 6, 0.25, ' cm'], ['punta', 'Punta', 'cursore', 5, 100, 5, ' %'], ['raccordo', 'Raccordo', 'cursore', 0, 3, 0.25, ' cm'], SIMM],
  maschera: [RAGGIO, FORZA, ['modo', 'Pennello', 'scelta', [['metti', 'Proteggi'], ['togli', 'Libera']]], SIMM],
  zona: [['raggio', 'Pennello zona', 'cursore', 0.5, 6, 0.5, ' cm'], ['sfumatura', 'Bordo sfumato', 'cursore', 50, 250, 10, ' %'], ['corsa', 'Corsa massima', 'cursore', 1, 10, 0.5, ' cm'], SIMM],
  stira: [['raggio', 'Presa attorno ai punti', 'cursore', 0.5, 8, 0.5, ' cm'], ['giri', 'Amalgama: passate', 'cursore', 0, 5, 1, ''], ['forza', 'Amalgama: forza', 'cursore', 0.05, 1, 0.05, ''], ['corsa', 'Corsa massima', 'cursore', 1, 20, 0.5, ' cm'], SIMM],
  riferimento: [['vista', 'Vista', 'scelta', [['fronte', 'Di fronte'], ['lato', 'Di lato']]], ['opacita', 'Trasparenza', 'cursore', 10, 100, 5, ' %'], ['altezza', 'Altezza', 'cursore', 20, 120, 1, ' cm'], ['su', 'Su o giù', 'cursore', -40, 40, 1, ' cm'], ['davanti', 'Sopra il modello (non solo dietro)', 'spunta'], ['mostra', 'Mostra l\'immagine', 'spunta']],
  sezione: [['asse', 'Fetta', 'scelta', [['oriz', 'Orizzontale'], ['fronte', 'Di fronte'], ['lato', 'Di lato']]], ['pos', 'Dove', 'cursore', 0, 100, 0.5, ' %'], ['taglia', 'Taglia la vista lì', 'spunta'], ['resta', 'Resta accesa con gli altri strumenti', 'spunta']],
  righello: [['resta', 'Misure sempre visibili', 'spunta']],
  punto: [FAMIGLIA], freccia: [FAMIGLIA],
}
const PARTENZA: Record<string, Valori> = {
  scegli: { maniglie: true, colori: false },
  gonfia: { raggio: 3, forza: 0.5, profilo: 'morbido', simm: true }, sgonfia: { raggio: 3, forza: 0.5, profilo: 'morbido', simm: true },
  argilla: { raggio: 3, forza: 0.5, spessore: 3, profilo: 'netto', simm: true }, stendi: { raggio: 3, forza: 0.5, profilo: 'morbido', simm: true },
  amalgama: { raggio: 3.5, forza: 0.6, giri: 2, profilo: 'morbido', simm: true }, strato: { raggio: 3, forza: 0.6, spessore: 3, profilo: 'netto', simm: true },
  appiattisci: { raggio: 3, forza: 0.5, profilo: 'netto', simm: true }, taglio: { raggio: 3, forza: 0.6, prof: 0, profilo: 'netto', simm: true },
  spigolo: { raggio: 2, forza: 0.5, pizzico: 25, simm: true }, solco: { raggio: 2, forza: 0.6, larghezza: 45, simm: true },
  liscia: { raggio: 3, forza: 0.5, giri: 1, simm: true }, tira: { raggio: 4, profilo: 'morbido', simm: true },
  proboscide: { raggio: 2, punta: 35, raccordo: 0.75, simm: true }, maschera: { raggio: 3, forza: 0.8, modo: 'metti', simm: true },
  zona: { raggio: 2.5, sfumatura: 100, corsa: 5, simm: true }, stira: { raggio: 3, giri: 2, forza: 0.6, corsa: 8, simm: true },
  riferimento: { vista: 'fronte', opacita: 45, altezza: 70, su: 0, davanti: false, mostra: true },
  sezione: { asse: 'oriz', pos: 55, taglia: false, resta: false }, righello: { resta: true },
  punto: { famiglia: true }, freccia: { famiglia: true },
}
export const NOMI: Record<string, string> = {
  scegli: 'Scegli massa', gonfia: 'Gonfia', sgonfia: 'Sgonfia', argilla: 'Argilla', stendi: 'Stendi (spatola)', amalgama: 'Amalgama', strato: 'Strato',
  appiattisci: 'Appiattisci', taglio: 'Taglio piano', spigolo: 'Spigolo', solco: 'Solco', liscia: 'Liscia', tira: 'Tira', proboscide: 'Proboscide', maschera: 'Maschera',
  zona: 'Estrusore a maniglia', stira: 'Stira (punti e maniglia)', riferimento: 'Riferimento sovrapposto', sezione: 'Sezione', righello: 'Righello', punto: 'Puntina', freccia: 'Freccia',
}
const AIUTO: Record<string, string> = {
  scegli: 'Clic su un muscolo per sceglierlo, poi trascina le maniglie gialle (attacchi e centro) o le azzurre (misure). Trascina fuori dal modello per girare la vista, rotella per avvicinarti.',
  gonfia: 'Passa sulla superficie per gonfiarla.', sgonfia: 'Passa sulla superficie per scavarla dolcemente.',
  argilla: 'Aggiunge materiale a strati piatti: con più passate fa piani netti e squadrati.',
  stendi: 'Spatola: spalma il materiale nella direzione in cui passi, prendendolo da dove parti.', amalgama: 'Riempie i passaggi fra due forme e le fonde, senza abbassare i rilievi.',
  strato: 'Alza la zona di uno spessore fisso: ripassando non cresce oltre. Per placche e muscoli piatti.', appiattisci: 'Porta la superficie su un piano: per gli spigoli dei piani toon.',
  taglio: 'Taglia ciò che sta sopra il piano del punto in cui parti: piani netti, look squadrato.',
  spigolo: 'Pizzica la superficie verso il centro del pennello: fa un bordo vivo, per esempio fra due muscoli.', solco: 'Incide un solco stretto lungo il passaggio.',
  liscia: 'Ammorbidisce la superficie (abbassa anche i rilievi).', tira: 'Prendi un punto e trascina: la superficie lo segue con una caduta morbida.',
  proboscide: 'Parti dalla superficie e trascina: tira fuori una forma lunga che si assottiglia (corna, dita, punte), fusa con il raccordo.',
  maschera: 'Dipingi la zona da proteggere (azzurra): gli altri pennelli non la toccano. «Libera» la toglie.',
  zona: 'Dipingi una zona, poi trascina la freccia: verso fuori estrude, verso dentro intrude. Doppio clic: zona nuova.',
  stira: 'Clicca uno o più punti del modello, poi trascina la maniglia d\'oro: la zona attorno ai punti si stira e, quando lasci, quello che hai steso si amalgama da solo. Doppio clic: punti nuovi.',
  riferimento: 'Carica un disegno di fronte o di lato: sta dietro il modello in trasparenza, per confrontare la sagoma. Resta acceso anche con gli altri strumenti.',
  sezione: 'Una fetta del modello come linea d\'oro, con larghezza e profondità. Sposta la fetta col cursore; «Taglia la vista» mostra il modello aperto lì.',
  righello: 'Clicca due punti del modello: misura la distanza in linea retta. Le misure restano finché non le cancelli.',
  punto: 'Clicca un punto del modello: la puntina va nel messaggio, con il muscolo che c\'è sotto.', freccia: 'Trascina da un punto a un altro: «stendi da qui a qui». La freccia va nel messaggio.',
}
const PIEDE: Record<string, [string, string][]> = {
  zona: [['zonaNuova', 'Zona nuova']], stira: [['stiraNuova', 'Punti nuovi']], maschera: [['mSvuota', 'Svuota'], ['mInverti', 'Inverti']],
  riferimento: [['rCarica', 'Carica immagine'], ['rGuarda', 'Guarda da qui']], righello: [['mCancella', 'Cancella misure']],
}
export const PENNELLI = ['gonfia', 'sgonfia', 'argilla', 'stendi', 'amalgama', 'strato', 'appiattisci', 'taglio', 'spigolo', 'solco', 'liscia', 'tira', 'proboscide', 'maschera']

const CHIAVE = 'scultura.impostazioni'
export const imp: Record<string, Valori> = copia(PARTENZA)
try { const s = JSON.parse(localStorage.getItem(CHIAVE) || '{}') as Record<string, Valori>; for (const k in s) if (imp[k]) imp[k] = { ...imp[k], ...s[k] } } catch { /* impostazioni rotte: si riparte dai valori di partenza */ }
const ricorda = () => { try { localStorage.setItem(CHIAVE, JSON.stringify(imp)) } catch { /* spazio pieno: restano per questa sessione */ } }
/** I valori dello strumento scelto (numeri, testi, spunte). */
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- i valori cambiano tipo per strumento: li legge chi li usa
export const I = (t = S.attrezzo): Record<string, any> => imp[t]
export const num = (t: string, k: string) => Number(imp[t][k])

const vis = (x: unknown, u: string) => (typeof x === 'number' ? String(x).replace('.', ',') : String(x)) + u
let quandoCambia: (t: string, k?: string) => void = () => {}
let quandoPiede: (id: string) => void = () => {}
export function suImpostazioni (f: typeof quandoCambia, piede: typeof quandoPiede) { quandoCambia = f; quandoPiede = piede }

/** Disegna il pannello dello strumento scelto. Lo strumento può aggiungere sotto le sue cose (fetta, misure). */
export function pannello (extra = '') {
  const t = S.attrezzo, v = imp[t]
  $('#pannello').innerHTML = `<h3>${esc(NOMI[t])}</h3><p>${esc(AIUTO[t])}</p>` + CAMPI[t].map((c) => {
    const [k, nome, tipo] = c
    if (tipo === 'cursore') return `<label class="riga"><span>${esc(nome)}</span><input type="range" data-k="${k}" min="${c[3]}" max="${c[4]}" step="${c[5]}" value="${v[k]}"><span>${esc(vis(v[k], c[6]))}</span></label>`
    if (tipo === 'spunta') return `<label class="spunta"><input type="checkbox" data-k="${k}" ${v[k] ? 'checked' : ''}> ${esc(nome)}</label>`
    return `<div class="riga"><span>${esc(nome)}</span><div class="scelte">${c[3].map(([val, et]) => `<button type="button" data-k="${k}" data-v="${val}" aria-pressed="${v[k] === val}">${esc(et)}</button>`).join('')}</div></div>`
  }).join('') + `<div class="piede"><button type="button" data-p="partenza">Valori di partenza</button>${(PIEDE[t] ?? []).map(([id, et]) => `<button type="button" data-p="${id}">${esc(et)}</button>`).join('')}</div>` + extra
}
$('#pannello').addEventListener('input', (e) => {
  const inp = e.target as HTMLInputElement, k = inp.dataset.k; if (!k) return
  const c = CAMPI[S.attrezzo].find((x) => x[0] === k)!
  imp[S.attrezzo][k] = inp.type === 'checkbox' ? inp.checked : Number(inp.value)
  if (c[2] === 'cursore') (inp.nextElementSibling as HTMLElement).textContent = vis(Number(inp.value), c[6])
  ricorda(); quandoCambia(S.attrezzo, k)
})
$('#pannello').addEventListener('click', (e) => {
  const b = (e.target as HTMLElement).closest('button'); if (!b) return
  if (b.dataset.p === 'partenza') { imp[S.attrezzo] = copia(PARTENZA[S.attrezzo]); ricorda(); quandoCambia(S.attrezzo); quandoPiede('ridisegna'); return }
  if (b.dataset.p) { quandoPiede(b.dataset.p); return }
  if (b.dataset.k) { imp[S.attrezzo][b.dataset.k] = b.dataset.v!; ricorda(); quandoCambia(S.attrezzo, b.dataset.k); quandoPiede('ridisegna') }
})
