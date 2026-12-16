// La SCELTA DEL TEMA (kit comune, kit/temi.css). Il tema si mette sulla radice del documento (data-tema) e cambia
// solo la pelle. Per ora si ricorda su questo dispositivo (ng.tema); diventerà uno strato dello stile dato dal server
// (direzione · dispositivo · potenza · momento · persona, Nico 14/12). I caratteri di un tema (licenza OFL, dentro il
// programma: niente rete) si scaricano solo quando quel tema si accende.

import './temi.css'

export type Tema = 'rpg' | 'pergamena' | 'fantascienza'
export const TEMI: { id: Tema; nome: string; ruolo: string }[] = [
  { id: 'rpg', nome: 'Cornici RPG', ruolo: 'tema guida' },
  { id: 'pergamena', nome: 'Pergamena', ruolo: 'collaudo' },
  { id: 'fantascienza', nome: 'Fantascienza', ruolo: 'terzo tema' },
]

const CARATTERI: Record<Tema, () => Promise<unknown>[]> = {
  rpg: () => [import('@fontsource/cinzel/latin-700.css'), import('@fontsource/alegreya-sans/latin-400.css'), import('@fontsource/alegreya-sans/latin-700.css')],
  pergamena: () => [import('@fontsource/im-fell-english/latin-400.css')],
  fantascienza: () => [import('@fontsource/chakra-petch/latin-500.css'), import('@fontsource/chakra-petch/latin-600.css')],
}

const leggi = (k: string) => { try { return localStorage.getItem(k) } catch { return null } }
const scrivi = (k: string, v: string | null) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v) } catch { /* senza memoria */ } }

export const temaSalvato = (): Tema => (TEMI.some((t) => t.id === leggi('ng.tema')) ? leggi('ng.tema') as Tema : 'rpg')
export const leggeroSalvato = () => leggi('ng.leggero') === '1'

/** Accende un tema (e la sua versione leggera) e lo ricorda su questo dispositivo. */
export function accendiTema(tema: Tema, leggero = leggeroSalvato()) {
  const radice = document.documentElement
  radice.dataset.tema = tema
  if (leggero) radice.dataset.leggero = ''; else delete radice.dataset.leggero
  scrivi('ng.tema', tema); scrivi('ng.leggero', leggero ? '1' : null)
  void Promise.all(CARATTERI[tema]()).catch(() => { /* senza il carattere si usa quello di riserva */ })
}
