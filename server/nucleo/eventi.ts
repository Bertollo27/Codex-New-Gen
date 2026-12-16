// GLI EVENTI della lingua comune dei cantieri (Nico 16/12/2026, docs/cantieri.md). Un motore o un modulo avvisa gli
// altri che qualcosa è successo («tempo.stagione.cambiata»): chi lo manda lo dichiara una volta, chi vuole saperlo si
// mette in ascolto. Il nome è prefisso.cosa.successo, al passato. I dati portano solo codici e valori semplici (testo,
// numeri, sì/no, elenchi e oggetti di questi), mai oggetti interni, così un modulo non dipende da come è fatto un altro.
// Un ascoltatore che sbaglia non ferma gli altri né chi ha mandato l'evento: il suo errore torna nell'esito.

const NOME = /^[a-z][a-z0-9]*(\.[a-z]+){2,}$/
type Ascoltatore = (dati: unknown) => void
const DICHIARATI = new Map<string, string>()
const ASCOLTO = new Map<string, Map<string, Ascoltatore>>()

function nomeValido(nome: string) {
  if (!NOME.test(nome)) throw new Error(`Nome d'evento non valido: ${nome} (prefisso.cosa.successo)`)
}

/** Chi manda un evento lo dichiara una volta, con una riga che dice quando succede. */
export function dichiaraEvento(nome: string, descrizione: string) {
  nomeValido(nome)
  if (DICHIARATI.has(nome)) throw new Error(`Evento già dichiarato: ${nome}`)
  DICHIARATI.set(nome, descrizione)
}

/** Mette in ascolto `chi` (il nome del modulo o del motore) di un evento. */
export function ascolta(nome: string, chi: string, fn: Ascoltatore) {
  nomeValido(nome)
  const m = ASCOLTO.get(nome) ?? new Map<string, Ascoltatore>()
  if (m.has(chi)) throw new Error(`${chi} ascolta già ${nome}`)
  m.set(chi, fn)
  ASCOLTO.set(nome, m)
}

function semplice(v: unknown): boolean {
  if (v === null || typeof v === 'string' || typeof v === 'boolean') return true
  if (typeof v === 'number') return Number.isFinite(v)
  if (Array.isArray(v)) return v.every(semplice)
  if (typeof v === 'object' && Object.getPrototypeOf(v) === Object.prototype) return Object.values(v as object).every(semplice)
  return false
}

/** Manda un evento dichiarato a tutti quelli in ascolto; risponde con gli errori di chi ha sbagliato (di solito nessuno). */
export function annuncia(nome: string, dati: unknown): { chi: string; errore: string }[] {
  if (!DICHIARATI.has(nome)) throw new Error(`Evento non dichiarato: ${nome}`)
  if (!semplice(dati)) throw new Error(`I dati di ${nome} devono essere solo codici e valori semplici`)
  const errori: { chi: string; errore: string }[] = []
  for (const [chi, fn] of ASCOLTO.get(nome) ?? []) {
    try { fn(structuredClone(dati)) } catch (e) { errori.push({ chi, errore: e instanceof Error ? e.message : String(e) }) }
  }
  return errori
}

/** Gli eventi dichiarati, con la loro descrizione. */
export function eventi(): { nome: string; descrizione: string }[] {
  return [...DICHIARATI].map(([nome, descrizione]) => ({ nome, descrizione })).sort((a, b) => a.nome.localeCompare(b.nome))
}
