# Specifica: sezione Dungeon dell'editor delle BM unificate

Distretto Mappe, cantiere Zona (sezione Dungeon) (passi F19-F22). Demo approvata da Nico il 17/12/2026
(https://claude.ai/artifact/G9vWVMEr9PduiwKQ3ULAwc). Nico 17/12: il dungeon non è una pagina a parte ma una
**sezione** dell'editor delle BM unificate (e, più avanti, delle scene) che apre strumenti propri per i sotterranei.

## Cosa fa il master

1. Dall'editor delle BM unificate preme «Dungeon ↓» e passa ai sotterranei; «← Zona» lo riporta sopra.
2. Sceglie il **tipo** (caverna, tana, cripta, tempio, sotterraneo costruito, rovine, fogna, miniera, labirinto; gli
   ultimi tre «da verificare», regole D27-D29) e il **profilo** (piccolo, normale, grande, intricato). Il dungeon nasce
   da solo seguendo la regola D30: programma delle stanze, grafo (stanze importanti in fondo, giri), forme e misure,
   porte, acqua, luci, crolli, trappole, arredo.
3. Rifinisce le **voci a matrioska** (stanze, corridoi, giri, porte, porte segrete, trappole, acqua, luci, crolli):
   blu = dal tipo, arancione = cambiata qui, ↺ torna al tipo.
4. Ritocca a mano: disegna una stanza o una grotta, collega due stanze, cambia la porta di un passaggio, toglie.
   Quello che tocca diventa **suo** (✋) e Rigenera non lo cambia; ↺ lo ridà al Codex. Ctrl+Z annulla.
5. Scheda della stanza: funzione, nome, forma, misure in caselle e metri (1 casella = 1,5 m), luce, acqua, crollo,
   segreta, porte e trappole dei passaggi, nota del master, altro arredo.
6. **Livelli**: aggiunge un livello sotto; la scala che scende sta sopra l'arrivo del livello di sotto. Ogni livello
   può avere un tipo suo.
7. **Ingresso** dall'editor di zone (cantina di un edificio, grotta, pozzo, botola).
8. **Quest**: le richieste stanno nel livello più profondo e restano sempre in vista (● obbligata, ○ facoltativa);
   «Sistema» le rimette nel programma.
9. Viste Master, Giocatori (spariscono porte e stanze segrete, trappole e arredo) e Grafo (rami, giri, profondità).

## Fuori da questa specifica

Ingresso e richieste vere (oggi esempi finché le pagine non si parlano), salvataggio vero nel mondo, resa dipinta,
sezione Dungeon dentro l'editor delle scene: passo 7 (processo vero) e cantieri vicini.
