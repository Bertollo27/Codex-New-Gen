// Le SCORCIATOIE DA TASTIERA (kit comune, tinykeys, meno di 1 KB: sempre acceso). «$mod» è Ctrl su Windows e Cmd sul Mac.
// Esempio: useEffect(() => scorciatoie({ '$mod+KeyK': apri }), []) — la funzione restituita le spegne.

import { tinykeys, type KeybindingsMap } from 'tinykeys'

/** Accende le scorciatoie sulla finestra; restituisce la funzione che le spegne (da usare nel return di useEffect). */
export const scorciatoie = (mappa: KeybindingsMap): (() => void) => tinykeys(window, mappa)

/** Vero quando si sta scrivendo in un campo: lì le lettere sono lettere, non comandi. */
export const scrivendo = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable=true]')
