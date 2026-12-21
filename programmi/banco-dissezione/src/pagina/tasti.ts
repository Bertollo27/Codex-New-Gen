// I TASTI COMUNI dell'annulla e del ripeti (Nico 21/12: «oltre all'undo ci deve essere il redo»), uguali in tutti i
// banchi: Ctrl+Z annulla, Ctrl+Y o Ctrl+Maiusc+Z ripete (pulsante «↷ Ripeti»).
export const eAnnulla = (e: KeyboardEvent) => (e.ctrlKey || e.metaKey) && !e.shiftKey && (e.key === 'z' || e.key === 'Z')
export const eRipeti = (e: KeyboardEvent) => (e.ctrlKey || e.metaKey) && (e.key === 'y' || e.key === 'Y' || ((e.key === 'z' || e.key === 'Z') && e.shiftKey))
