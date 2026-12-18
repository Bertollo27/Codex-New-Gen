# Lavori del distretto Mondo 3D

Registro del distretto (CA6-CA8, `docs/cantieri.md`): chi sta facendo cosa, le regole del campo e le decisioni di Nico.
Ogni thread che lavora nel distretto legge `flusso.md`, questo file e il progetto del suo cantiere
(`cantieri/<cantiere>/progetto/`) prima di iniziare, e li aggiorna nella stessa PR che cambia il lavoro.

- Ramo del distretto: `distretto/mondo-3d` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico). Il
  vecchio ramo `cantiere/mondo-3d` non si usa più. I rami dei cantieri (`cantiere/mondo-3d-<cantiere>`) nascono da qui.
- Cantieri: `materiali` (F1, F17, F19), `oggetti` (F2-F4, F14-F16, F18, F25), `creature` (F5-F8, F20, F21, F29, F32,
  F41), `cottura` (F26-F28, F30, F31, F34, F43, F44). Tolti il 17/12/2026: F33, F36. Comuni del distretto: F10, F23, F35, F37-F40. Del core: F9, F11-F13,
  F22, F24.
- Pagina interattiva del flusso: https://claude.ai/artifact/WV4ohNTDU5CLeFrLGnMzkd (ricavata da `flusso.md`).

## Chi fa cosa

| Thread | Ramo | Cantiere | Passi | Adesso |
|---|---|---|---|---|
| Disegnare il flusso completo del cantiere 3D | `claude/project-thread-a6ago5` | distretto | tutto il flusso, allineamento dei thread | costituzione del cantiere (questa PR) |
| Completare la libreria dei materiali 3D di NG | suo | materiali, oggetti, cottura | F1, F2, F3, F4, F10, F13, F14-F19, F25, F26, F28, F30, F31, F34, F42 | prove sul pc2 (PRV-0007): osteria e mappa giocabile fotografate dal modello, recita con Quaternius e UAL; messa in regola quando Nico conferma la decisione 6 |
| Progettare editor e revisione della libreria 3D in NG | `claude/project-thread-y7oqnv` | oggetti | F13 (pagina di revisione), F14 (editor del pezzo) | pagina «Pezzi» con simulazioni (passo 6), demo approvata il 18/12/2026 |
| Progettare le BM costruite in 3D | suo | cottura, creature, distretto | F27, F35, F37, F38, F40, F41 | fermo dopo l'ok alla camera per livello |
| Ordinare la libreria 3D di NG su D | suo (lavora sul pc2, fuori dal repository) | creature, distretto | F5, F6, F7, F21, F23 | limiti dei giunti fatti; stato dei passi sotto |
| Creare una libreria 3D coerente di creature | suo (lavora sul pc2) | creature | F8, F20, F32 | studio del viso, fonte per le bestie |
| Costruire cassaforte e centralino (librerie del core) | core | core | F9, F11, F12, F22, F24 | vocabolario a faccette in attesa; i passi del core cambiano solo con `docs/core.md` |

Primo lavoro del distretto (decisione 3 del 16/12): la **messa in regola** del modulo, che porta anche il codice di
oggi nelle cartelle dei cantieri (cosa va dove: `lavori.md` di ogni cantiere). La porta al posto delle prese
dirette in `server/materiali.ts`, che poi si tolgono da `test/porta-eccezioni.json`. Blender dal centralino. Annulla
del nucleo. Parole di stato dalla scheda delle variabili. Le richieste al core sono in `modulo.json` › `chiede`.

## Stato dei passi sul pc2 (D:\NG-3D, 16/12/2026)

- **F5 manichino**: MAN-0001 è il burattino, approvato nel metodo da Nico il 16/12. Testa UAL standard (il viso nuovo
  arriva da F20/creature). 54 pezzi, 59 giunti; modi Libero, Registro e Burattino; IK su mani, piedi e bacino; avviso
  di contatto.
- **F6 movimenti**: UAL1 + UAL2 (MOV-0001/0002, 86 clip con un codice ciascuna) e UAL1 Godot (MOV-0003). Scheletro
  Quaternius a 65 ossa; il manichino usa le ossa DEF-*.
- **F7 vestiti e armi**: prova PRV-0001 col Knight Quaternius (VES-0037…0046, 0074) e la spada OGG-0001. Corpo e
  vestiti hanno scheletri separati (riposo diverso di 3-6 cm). 73 codici VES riservati.
- **F21 limiti dei giunti**: Limit Rotation e IK su 49 ossa; fasce decise da Nico il 16/12 (verde anatomico; giallo
  20%, 35% per collo, polso, piede e torsioni, minimo 10°, 5° le dita; rosso = blocco); profili atletico, rigido e
  cartone; anca e ginocchio collegati; registro delle infrazioni con voto di forzatura; tutto in `limiti-giunti.json`
  (MAN-0016).
- **F23 magazzino**: `indice.json`/`.csv` a codici fissi e `indice.py`; manifesti per Blender 4.5.15 portabile,
  Ucupaint, ArmorPaint; le cose superate in D:\NG-3D-fuori; circa 730 file non catalogati in `prove\` (osteria).
- **F34 aiuti del rilievo**: dopo il commento di Nico (16/12 13:46, «forse è il metodo D che funziona meglio») la
  proposta è camera a 80°, altezza del terreno ×2 solo in cottura (le quote di gioco restano vere), bordo sempre
  acceso, tratteggio e livelli a richiesta. Aspetta il sì esplicito.

## Regole del campo

Valgono per tutti i cantieri del distretto: misure in metri; camera a 80° ortografica verso nord, 100 px/m;
materiali solo da ricette nostre; Blender lanciato solo dal centralino (dopo la messa in regola); parole interne col
prefisso `mondo3d`.

## Decisioni di Nico

- 15/12/2026: Mondo 3D come modulo separato fuori dal core, prodotto a gradi in formato definitivo.
- 15/12/2026: camera fissata a 80° per Atlante, Zona e Luogo, ortografica verso nord, 100 px/m.
- 15/12/2026: materiali solo da ricette procedurali nostre, niente texture scaricate; asset già esistenti esclusi in toto.
- 16/12/2026: prima gli oggetti singoli, le composizioni dopo; varianti di stagione dal motore del tempo, il master
  può forzarle; armi rozze approvate.
- 16/12/2026: cantieri modulari; il Mondo 3D resta su `main` com'è, il lavoro nuovo va su `cantiere/mondo-3d`.
- 16/12/2026: flusso completo del 3D approvato in linea di massima, con «chi opera» su ogni passo; il cantiere 3D è
  questo (Mondo 3D), creature comprese.
- 16/12/2026: tre livelli core > distretto > cantiere (CA7-CA9); Mondo 3D diventa distretto con quattro cantieri
  (materiali, oggetti, creature, cottura); «Pezzi e trame» confluisce negli oggetti.
- 16/12/2026 (21:34): passo nuovo F42 «Scomposizione in parti», obbligatorio quando un asset è approvato e passa alla
  fase successiva: parti separate, ognuna con ruolo, materiale di base, tinta, valori ammessi per gli assi e codice
  fisso, nella scheda e negli extra del glTF; nelle demo no, per restare veloci. Cantiere oggetti.
- 16/12/2026 (22:11): passi nuovi nel cantiere cottura. F43 «Compressione e livelli di dettaglio» con meshoptimizer
  (gltfpack, MIT), obbligatorio in cottura e base delle BM unificate. F44 «Mappa dei passaggi» con recast-navigation-js
  (MIT) per la navigazione dei PNG, preparata in cottura; prima di inserirla si misura sul pc2 (osteria, 50 PNG).
- 17/12/2026: FOTO DAL MODELLO. Visti l'osteria e la mappa giocabile ricavate dal 3D con i nostri materiali e luci
  ambientali vere, Nico: «il livello grafico della locanda è altissimo così, non servono ulteriori cotture».
  Niente cottura in anticipo né pittura: si lavora direttamente su modelli e materiali (texture generiche per
  materiale, specifiche per un pezzo solo quando serve); l'editor si concentra sul creare bei pezzi, che si animano
  e si fotografano direttamente sul modello. F30 diventa «Foto dal modello»; tolti F33 (pittura dello sfondo) e F36 (figurina dipinta). La decisione 4
  (pittura) è chiusa. F31 resta, rinominato «Foto in anticipo per variante» (Nico 17/12 10:47: «quella forse serve»).
- 17/12/2026 (13:18): TUTTO PER FOTO. Dopo la recita in taverna (video troppo pesante, lento da caricare e da fare):
  fondo, tetti ed esterni = foto di ogni piano del modello senza gli oggetti interattivi, con luce statica (F30);
  oggetti interattivi = foto della libreria per stato; movimenti spezzati in fotogrammi (F32); luce che cambia al
  Tavolo mimata come linea di vista e zona di luce (F35); pochi punti di fuoco strategici fotografati apposta come
  varianti di luce (F31). Niente Forge, niente altre cotture.

## Decisioni in attesa

1. **Due indici che si sovrappongono** (F22, F23): l'anagrafe del core e l'indice di D:\NG-3D contano cose diverse
   con codici diversi. Proposta: l'anagrafe è l'unico elenco di ciò che entra nel programma; D:\NG-3D resta il
   magazzino dei file pesanti, coi codici dell'anagrafe accanto ai suoi.
2. **Le creature non hanno una scheda** (F20): proposta di usare la stessa accoglienza in 5 passi (F9-F13) e una
   scheda della creatura gemella di quella del pezzo (misura, scheletro, vestiti ammessi, stati).
3. **Confine fra libreria e Mondo 3D** (F22, F27, F30): proposta: la libreria dà solo pezzi verificati, il Mondo 3D li
   usa attraverso le azioni del core e non ne tiene copie sue.
4. **La pittura** (F33, F36): chiusa il 17/12/2026, niente pittura (foto dal modello).
5. **Strato sfondo o entità (F16) e foto in anticipo per variante (F31)**: cosa sta nella foto di fondo, cosa resta
   entità slegata al Tavolo e quali varianti si fotografano prima.
6. **Ordine dei lavori**: la messa in regola del modulo prima di aggiungere pezzi nuovi.
7. **Licenze da controllare** (F4, F9): Smith, Tools e RPG, prima che entri un loro pezzo.
