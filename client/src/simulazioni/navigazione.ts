// La NAVIGAZIONE: l'albero delle schermate che il telecomando mostra (Nico, 13/12/2026; telecomando dal 16/12/2026).
// Primo giro: Storia, Officina, Tavolo (restano sempre); ogni voce può portarsi dietro le sue pagine, fino a 5 livelli.
// La forma delle raggiere è del sigillo di prima: non la usa più nessuno, esce col passaggio al back (il suo tipo sta
// nel core). SIMULAZIONE: va nel back con l'ossatura delle pagine.

import { simula, Errore, type Banco } from './catalogo.ts'
import type { FormaRaggiere, Navigazione, Schermata, VoceNavigazione } from '../../../condiviso/tipi.ts'

export const GIRI = 5

// L'albero dello scheletro su Penpot e della mappa di progetto (Nico, 14/12/2026): ogni voce ha un id fisso,
// che non cambia se Nico la rinomina; cosa c'è in ogni pagina lo dice pagine.ts.
const v = (id: string, nome: string, figli: VoceNavigazione[] = []): VoceNavigazione => ({ id, nome, figli })
export const ALBERO_BASE: VoceNavigazione[] = [
  // Storia: l'ambiente dove nasce la trama, dal breve al generico.
  // niente icone: le pagine non sono nella legenda delle icone (14/12/2026); chiuso, il sigillo mostra l'iniziale
  v('storia', 'Storia', [v('storia-trama', 'Trama'), v('storia-quest', 'Quest')]),
  v('officina', 'Officina', [
    v('officina-mondo', 'Mappa del mondo', [v('officina-atlante', 'Atlante'), v('officina-zona', 'Zona'), v('officina-luogo', 'Luogo')]),
    v('officina-editor', 'Editor', [v('officina-manichini', 'Manichini'), v('officina-suono', 'Suono', [v('officina-suono-brani', 'Brani ed effetti')]), v('officina-effetti', 'Effetti grafici'), v('officina-superfici', 'Superfici')]),
    v('officina-glifo', 'Glifo'), v('officina-bacheca', 'Bacheca'), v('officina-scena', 'Scena'),
    v('officina-scontri', 'Scontri'), v('officina-giocatori', 'Giocatori'),
  ]),
  v('tavolo', 'Tavolo', [
    v('tavolo-mappa', 'Mappa'), v('tavolo-glifo', 'Glifo'), v('tavolo-bacheca', 'Bacheca'),
    v('tavolo-scena', 'Scena'), v('tavolo-scontri', 'Scontri'), v('tavolo-giocatori', 'Giocatori'),
  ]),
]
// compatta fino a 5 giri: le fasce si assottigliano andando in fuori
export const FORMA_BASE: FormaRaggiere = { sigillo: { raggio: 42, x: 46, y: 46, attivazione: 72 }, spessori: [56, 50, 46, 42, 40], pesoAperta: 2.4, da: -4, a: 94, stacco: 2 }

const tra = (x: unknown, min: number, max: number, base: number, passo = 1) => {
  const n = Number(x)
  return Number.isFinite(n) ? Math.max(min, Math.min(max, Math.round(n / passo) * passo)) : base
}

type Versione = { albero: VoceNavigazione[]; forma: FormaRaggiere }
const versioni = async (banco: Banco) => ((await banco.leggi('navigazione')) as Versione[] | null) ?? []

/** Il pannello com'è adesso: l'ultima versione salvata, o quello di base. */
export async function leggiNavigazione(banco: Banco): Promise<Navigazione> {
  const v = await versioni(banco), u = v.at(-1)
  return u ? { versione: v.length, albero: u.albero, forma: formaValida(u.forma) } : { versione: 0, albero: ALBERO_BASE, forma: FORMA_BASE }
}

/** Tutti gli id dell'albero, a ogni giro. */
export function idSchermate(albero: VoceNavigazione[]): Schermata[] {
  return albero.flatMap((v) => [v.id, ...idSchermate(v.figli)])
}

/** Il controllo di una schermata che arriva dall'interfaccia: deve stare nell'albero. */
export async function schermataValida(banco: Banco, x: unknown): Promise<Schermata> {
  if (typeof x !== 'string' || !idSchermate((await leggiNavigazione(banco)).albero).includes(x)) throw new Errore('Schermata sconosciuta')
  return x
}

/** Il controllo della forma letta dal banco: misure tenute dentro limiti sensati, sempre 5 giri. */
export function formaValida(x: unknown): FormaRaggiere {
  const o = (x ?? {}) as Record<string, unknown>
  const sp = Array.isArray(o.spessori) ? o.spessori : []
  const da = tra(o.da, -30, 60, FORMA_BASE.da)
  const sg = (o.sigillo ?? {}) as Record<string, unknown>, raggio = tra(sg.raggio, 30, 260, FORMA_BASE.sigillo.raggio)
  return {
    // il centro può uscire dallo schermo, ma almeno 30 px di cera restano visibili in ogni direzione
    sigillo: { raggio, x: tra(sg.x, 30 - raggio, 200, FORMA_BASE.sigillo.x), y: tra(sg.y, 30 - raggio, 200, FORMA_BASE.sigillo.y),
      // l'area di apertura al passaggio del mouse: mai più piccola del sigillo
      attivazione: tra(sg.attivazione, raggio, raggio + 400, raggio + 30) },
    spessori: Array.from({ length: GIRI }, (_, i) => tra(sp[i], 28, 120, FORMA_BASE.spessori[i])),
    pesoAperta: tra(o.pesoAperta, 1, 5, FORMA_BASE.pesoAperta, 0.1),
    da, a: tra(o.a, da + 30, 120, Math.max(da + 30, FORMA_BASE.a)),
    stacco: tra(o.stacco, 0, 12, FORMA_BASE.stacco),
  }
}

simula({
  nome: 'navigazione.leggi', area: 'Navigazione', descrizione: 'Il pannello a sigillo: albero delle schermate e forma delle raggiere',
  esegui: (banco) => leggiNavigazione(banco),
})
