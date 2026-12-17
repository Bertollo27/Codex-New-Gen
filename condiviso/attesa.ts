// I TIPI DELL'ATTESA (Nico 16-17/12): sigillo d'attesa delle pagine e registro delle lentezze del server.
// Stanno qui e non in tipi.ts per tenere i file sotto il limite di righe del passaporto.

/** Il tipo d'attesa: decide la soglia oltre la quale il sigillo diventa ambra e l'attesa finisce nel registro delle lentezze. */
export type TipoAttesa = 'azione' | 'anteprima' | 'grosso'
/** Un pezzo che aspetta (sigillo d'attesa): cosa aspetta, tipo, posto in coda (1 = il prossimo, null = già partito),
 *  avanzamento 0-1 se noto, da quando (ms), lenta = ha superato la soglia d'avviso del suo tipo. */
export interface Attesa { id: string; cosa: string; tipo: TipoAttesa; posto: number | null; avanzamento: number | null; da: number; lenta: boolean }
/** Una riga del registro delle lentezze (forma in condiviso/schemi/lentezza.schema.json). */
export interface Lentezza { cosa: string; tipo: TipoAttesa; durataMs: number; dispositivo: 'pc' | 'telefono'; quando: string }
/** Una voce della classifica delle lentezze: il pezzo, quante volte è stato lento, mediana e massimo, l'ultima volta. */
export interface VoceLentezze { cosa: string; tipo: TipoAttesa; volte: number; medianaMs: number; massimoMs: number; ultima: string }
