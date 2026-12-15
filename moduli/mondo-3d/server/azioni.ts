// Le azioni del modulo Mondo 3D (grado 1: il progetto grezzo con le proprietà). Tutte cominciano con «mondo3d.».
import { registraAzione } from './catalogo.ts'
import { aggiungiValore, cambiaValore, vocabolario } from './vocabolario.ts'
import { aggiungiForma, annulla, cambiaForma, crea, duplicaForma, elenco, grezzo, leggi, proprieta, rinomina, togli, togliForme, vista } from './progetti.ts'
import { gltf } from './gltf.ts'
import { camera, fissa, imposta, prova, sblocca } from './camera.ts'
import { cuoci, impostaBlender, stato as statoCottura } from './cottura.ts'
import { copertura, cuociCampioni, decidi, elencoCombinazioni, elencoMateriali, libreria, scegli } from './materiali.ts'
import { elencoSagome } from './sagome.ts'

type D = Record<string, unknown>
const d = (x: unknown): D => (x && typeof x === 'object' ? x as D : {})
const area = 'Mondo 3D'

registraAzione({ nome: 'mondo3d.vocabolario.leggi', area, descrizione: 'Le proprietà che una forma può portare e i valori del vocabolario, ognuno col suo codice fisso.', esegui: (ctx) => vocabolario(ctx) })
registraAzione({ nome: 'mondo3d.valore.aggiungi', area, descrizione: 'Aggiunge un valore al vocabolario (proprietà, nome, colore per materiale e tinta).', esegui: (ctx, x) => aggiungiValore(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.valore.cambia', area, descrizione: 'Rinomina un valore o ne cambia il colore: il codice resta, le forme che lo usano seguono.', esegui: (ctx, x) => cambiaValore(ctx, d(x)) })

registraAzione({ nome: 'mondo3d.progetti.elenco', area, descrizione: 'I progetti grezzi, con livello e numero di forme.', esegui: (ctx) => elenco(ctx) })
registraAzione({ nome: 'mondo3d.progetto.crea', area, descrizione: 'Un progetto grezzo nuovo e vuoto (luogo, zona o atlante).', esegui: (ctx, x) => crea(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.progetto.leggi', area, descrizione: 'Il progetto con le sue forme, già col colore del grezzo.', esegui: (ctx, x) => leggi(ctx, d(x).progetto) })
registraAzione({ nome: 'mondo3d.progetto.rinomina', area, descrizione: 'Cambia il nome del progetto (il codice resta).', esegui: (ctx, x) => rinomina(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.progetto.togli', area, descrizione: 'Cancella un progetto e la sua storia.', esegui: (ctx, x) => togli(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.progetto.annulla', area, descrizione: 'Torna alla versione di prima del progetto (fino a 50 passi).', esegui: (ctx, x) => annulla(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.progetto.gltf', area, descrizione: 'Il progetto come file glTF, con le proprietà di ogni forma per la cottura in Blender.',
  esegui: (ctx, x) => { const p = vista(ctx, grezzo(ctx, d(x).progetto)); const c = new Map(p.forme.map((f) => [f.codice, f.colore])); return gltf(ctx, p.codice, (f) => c.get(f.codice)!) } })

registraAzione({ nome: 'mondo3d.forma.aggiungi', area, descrizione: 'Aggiunge una forma base (blocco, cilindro, piano, sfera, cono, muro curvo) appoggiata a terra.', esegui: (ctx, x) => aggiungiForma(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.forma.cambia', area, descrizione: 'Cambia nome, posizione, rotazione o misure di una forma (metri e gradi); sul muro curvo anche angolo e spessore.', esegui: (ctx, x) => cambiaForma(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.forma.proprieta', area, descrizione: 'Scrive o toglie (null) proprietà su una o più forme insieme.', esegui: (ctx, x) => proprieta(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.forma.duplica', area, descrizione: 'Copia una forma con tutte le sue proprietà, accanto alla prima.', esegui: (ctx, x) => duplicaForma(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.forma.togli', area, descrizione: 'Toglie una o più forme dal progetto.', esegui: (ctx, x) => togliForme(ctx, d(x)) })

registraAzione({ nome: 'mondo3d.camera.leggi', area, descrizione: "L'inclinazione della camera di Atlante, Zona e Luogo (ortografica, verso nord) e se è fissata per la campagna.", esegui: (ctx) => camera(ctx) })
registraAzione({ nome: 'mondo3d.camera.imposta', area, descrizione: "Cambia l'inclinazione della camera di un livello (da 30 a 90 gradi, a passi di 5), finché non è fissata.", esegui: (ctx, x) => imposta(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.camera.fissa', area, descrizione: 'Fissa la camera per la campagna: figure e luoghi si cuociono a quegli angoli.', esegui: (ctx) => fissa(ctx) })
registraAzione({ nome: 'mondo3d.camera.sblocca', area, descrizione: 'Sblocca la camera fissata (dopo un cambio va ricotto tutto).', esegui: (ctx) => sblocca(ctx) })
registraAzione({ nome: 'mondo3d.camera.prova', area, descrizione: "Apre l'ambiente d'esempio di un livello per provare la camera (lo crea la prima volta).", esegui: (ctx, x) => prova(ctx, d(x)) })

registraAzione({ nome: 'mondo3d.cottura.stato', area, descrizione: "Com'è la cottura di un progetto (mai fatta, in corso, fatta, errore) e dove sta Blender.", esegui: (ctx, x) => statoCottura(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.cottura.cuoci', area, descrizione: 'Cuoce il progetto con Blender e la camera del suo livello: immagine, strato dei tetti e maschere.', esegui: (ctx, x) => cuoci(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.cottura.blender', area, descrizione: 'Dice al modulo dove sta Blender (il percorso di blender.exe).', esegui: (ctx, x) => impostaBlender(ctx, d(x)) })

const areaM = 'Mondo 3D · Materiali'
registraAzione({ nome: 'mondo3d.sagome.elenco', area: areaM, descrizione: 'Le sagome degli oggetti (tavolo, sedia…): assi della forma, valori e quante combinazioni valide.', esegui: () => elencoSagome() })
registraAzione({ nome: 'mondo3d.materiali.elenco', area: areaM, descrizione: 'Le schede dei materiali della libreria, ognuna con la sua ricetta procedurale.', esegui: (ctx) => elencoMateriali(ctx) })
registraAzione({ nome: 'mondo3d.materiale.leggi', area: areaM, descrizione: "La scheda di un materiale con la prova della libreria (errori, Da fare, avvisi), le combinazioni escluse, le decisioni e i campioni.", esegui: (ctx, x) => libreria(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.materiale.combinazioni', area: areaM, descrizione: "Le combinazioni valide di un materiale, ognuna col suo codice fisso e il campo d'uso calcolato.", esegui: (ctx, x) => elencoCombinazioni(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.materiale.copertura', area: areaM, descrizione: "Quante combinazioni servono ogni incrocio di due campi d'uso (di base ceto × condizione): gli zeri sono i buchi.", esegui: (ctx, x) => copertura(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.materiale.scegli', area: areaM, descrizione: 'Il materiale per un luogo: la combinazione fissa del gruppo di forme e la versione A/B/C della forma.', esegui: (ctx, x) => scegli(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.materiale.campioni', area: areaM, descrizione: 'Cuoce con Blender un campione per ogni valore e lo confronta con la base (rilievo e colore).', esegui: (ctx, x) => cuociCampioni(ctx, d(x)) })
registraAzione({ nome: 'mondo3d.materiale.decidi', area: areaM, descrizione: 'La revisione di un valore: approvato, rilievo suo (cambia la regola per sempre), fuori, o di nuovo da rivedere.', esegui: (ctx, x) => decidi(ctx, d(x)) })

export { catalogo, esegui, Errore, type Contesto } from './catalogo.ts'
