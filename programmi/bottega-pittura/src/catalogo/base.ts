// AGGANCIO ALLA BASE COMUNE dei programmi a sé (Nico 20/12/2026: Banco e Bottega sulla stessa base, così si possono
// fondere). La base la scrive il thread del Banco in programmi/base-comune/; la Bottega non ne fa copie. Finché quella
// cartella non è unita, qui si prende il necessario dall'archivio del Banco così com'è: quando arriva, cambiano solo
// questi import.
export { aggiungiRiga, esiste, scriviJson } from '../../../banco-dissezione/src/archivio/disco.ts'
export { codiceDaImpronta, jsonStabile, sha256 } from '../../../banco-dissezione/src/archivio/firme.ts'
