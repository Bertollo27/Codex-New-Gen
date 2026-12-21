// FORME DELLE RICETTE A SOLIDI condivise da programma e pagina (la pagina non deve tirarsi dentro manifold).
export const TIPI_LIBRERIA = ['corpi-e-anatomia', 'parti-del-corpo', 'creature', 'oggetti-e-armi', 'vestiti-e-armature', 'scene-e-ambienti', 'tecniche-e-stili', 'movimenti'] as const
export interface Misure { pezzi: { nome: string; triangoli: number; volume_cm3: number; fori: number }[]; ms: number }
