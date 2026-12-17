// IL MOVIMENTO DELL'INTERFACCIA (Nico 17/12/2026): CSS e View Transitions per primi, AutoAnimate per gli elenchi che
// cambiano, Motion (kit/moto.ts) per i movimenti che seguono la mano. Niente GSAP, Animate.css o React Bits (licenze).
// Durate e curve vengono SEMPRE dai token del tema (--t-durata…), così il tema leggero e «riduci movimento» valgono
// ovunque.

import { useAutoAnimate } from '@formkit/auto-animate/react'

/** Una durata del tema in millisecondi: 'breve' | 'normale' | 'lunga'. */
export function durata(quale: 'breve' | 'normale' | 'lunga' = 'normale'): number {
  const v = getComputedStyle(document.documentElement).getPropertyValue(quale === 'normale' ? '--t-durata' : `--t-durata-${quale}`).trim()
  return v.endsWith('ms') ? parseFloat(v) : parseFloat(v) * 1000 || 0
}

/** Cambia la pagina con una View Transition (dissolvenza fra prima e dopo) dove il browser la sa fare. */
export function transizione(cambia: () => void) {
  const d = document as Document & { startViewTransition?: (f: () => void) => unknown }
  if (d.startViewTransition && durata() > 0) d.startViewTransition(cambia); else cambia()
}

/** Un elenco che si anima da solo quando le voci entrano, escono o cambiano posto: <ul ref={useElencoAnimato()}>. */
export function useElencoAnimato<T extends HTMLElement>() {
  const [ref] = useAutoAnimate<T>((el, azione, prima, dopo) => {
    const t = durata()
    const quadri = azione === 'add' ? [{ opacity: 0, transform: 'scale(.96)' }, { opacity: 1, transform: 'scale(1)' }]
      : azione === 'remove' ? [{ opacity: 1 }, { opacity: 0 }]
      : [{ transform: `translate(${(prima?.left ?? 0) - (dopo?.left ?? 0)}px, ${(prima?.top ?? 0) - (dopo?.top ?? 0)}px)` }, { transform: 'translate(0, 0)' }]
    return new KeyframeEffect(el, quadri, { duration: t, easing: 'ease-out' })
  })
  return ref
}
