# Lavori del cantiere Mondo 3D

Registro del cantiere (CA6, `docs/cantieri.md`): chi sta facendo cosa e le decisioni di Nico. Ogni thread che lavora qui
legge `flusso.md` e questo file prima di iniziare, e li aggiorna nella stessa PR che cambia il lavoro.

- Ramo del cantiere: `cantiere/mondo-3d` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico).
- Pagina interattiva del flusso: https://claude.ai/artifact/WV4ohNTDU5CLeFrLGnMzkd (ricavata da `flusso.md`).

## Chi fa cosa

| Thread | Ramo | Passi | Adesso |
|---|---|---|---|
| Disegnare il flusso completo del cantiere 3D | `claude/project-thread-a6ago5` | tutto il flusso, allineamento dei thread | costituzione del cantiere (questa PR) |
| Completare la libreria dei materiali 3D di NG | suo | F1, F2, F3, F4, F10, F13, F14-F19, F25, F26, F28, F30, F31, F34 | ricuocere i 176 pezzi del MegaKit, aspetta il via di Nico |
| Progettare le BM costruite in 3D | suo | F27, F33, F35, F37, F38, F40, F41 | fermo dopo l'ok alla camera per livello |
| Ordinare la libreria 3D di NG su D | suo (lavora sul pc2, fuori dal repository) | F5, F6, F7, F21, F23 | card sui limiti dei giunti |
| Creare una libreria 3D coerente di creature | suo (lavora sul pc2) | F8, F20, F32, F36 | studio del viso, fonte per le bestie |
| Costruire cassaforte e centralino (librerie del core) | core | F9, F11, F12, F22, F24 | vocabolario a faccette in attesa; i passi del core cambiano solo con `docs/core.md` |

Primo lavoro del cantiere (decisione 3 del 16/12): la **messa in regola** del modulo. La porta al posto delle prese
dirette in `server/materiali.ts`, che poi si tolgono da `test/porta-eccezioni.json`. Blender dal centralino. Annulla
del nucleo. Parole di stato dalla scheda delle variabili. Le richieste al core sono in `modulo.json` › `chiede`.

## Decisioni di Nico

- 15/12/2026: Mondo 3D come modulo separato fuori dal core, prodotto a gradi in formato definitivo.
- 15/12/2026: camera fissata a 80° per Atlante, Zona e Luogo, ortografica verso nord, 100 px/m.
- 15/12/2026: materiali solo da ricette procedurali nostre, niente texture scaricate; asset già esistenti esclusi in toto.
- 16/12/2026: prima gli oggetti singoli, le composizioni dopo; varianti di stagione dal motore del tempo, il master
  può forzarle; armi rozze approvate.
- 16/12/2026: cantieri modulari; il Mondo 3D resta su `main` com'è, il lavoro nuovo va su `cantiere/mondo-3d`.
- 16/12/2026: flusso completo del 3D approvato in linea di massima, con «chi opera» su ogni passo; il cantiere 3D è
  questo (Mondo 3D), creature comprese.

## Decisioni in attesa

1. **Due indici che si sovrappongono** (F22, F23): l'anagrafe del core e l'indice di D:\NG-3D contano cose diverse
   con codici diversi. Proposta: l'anagrafe è l'unico elenco di ciò che entra nel programma; D:\NG-3D resta il
   magazzino dei file pesanti, coi codici dell'anagrafe accanto ai suoi.
2. **Le creature non hanno una scheda** (F20): proposta di usare la stessa accoglienza in 5 passi (F9-F13) e una
   scheda della creatura gemella di quella del pezzo (misura, scheletro, vestiti ammessi, stati).
3. **Confine fra libreria e Mondo 3D** (F22, F27, F30): proposta: la libreria dà solo pezzi verificati, il Mondo 3D li
   usa attraverso le azioni del core e non ne tiene copie sue.
4. **La pittura** (F33, F36): resta il filtro finale della demo dell'osteria, oppure si dipinge sul modello con
   ArmorPaint o Ucupaint? Va scelto quale passo fanno, se lo fanno.
5. **Strato sfondo o entità (F16) e cottura per variante (F31)**: due proposte che decidono quanto si cuoce prima e
   quanto al Tavolo.
6. **Ordine dei lavori**: la messa in regola del modulo prima di aggiungere pezzi nuovi.
7. **Licenze da controllare** (F4, F9): Smith, Tools e RPG, prima che entri un loro pezzo.
