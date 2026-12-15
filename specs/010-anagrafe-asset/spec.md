# Specifica: Anagrafe comune degli asset

**Da**: Nico, 15/12/2026 («procedi, serve anche al censimento»). **Stato**: nel back, unito.

## Perché
Tutte le librerie (superfici, suoni, oggetti, effetti…) hanno bisogno dello stesso posto dove registrare gli asset:
codice fisso, cartelle ordinate dal nome dell'export, tag, credito, revisione coi voti. Serve alla filiera di
«Importa asset» per scrivere quello che entra, e al censimento per tenere quello che resta fuori.

## Requisiti
- **RF-1** Un solo file per tutte le librerie, `dati/librerie.codex`, con migrazioni numerate proprie.
- **RF-2** Le librerie sono un elenco nel back con il prefisso dei codici (per ora: superfici, `su`).
- **RF-3** Scheda di variante: codice `sv-`, nome unico nella libreria, cartella dal nome, assi con valori; togliere un
  valore lo toglie dagli asset che lo avevano.
- **RF-4** Asset: codice fisso prefisso-àncora; cartella e nome dal nome dell'export (la prima cartella è la libreria);
  un percorso è unico; i valori devono stare negli assi della sua scheda; tag in minuscolo; origine nostro, esterno o
  vecchio (il vecchio vuole la fonte, l'esterno vuole il credito con licenza ammessa).
- **RF-5** Rinominare o spostare cambia cartella e nome, mai il codice. Le letture rispondono da un indice in memoria
  (per codice e per percorso), riempito con una lettura all'apertura.
- **RF-6** Revisione (RV2-RV6): entra «in revisione», usabile subito; dieci voti decidono a maggioranza; 5 a 5 è pareggio,
  i voti si fermano e decide il master; il master approva, boccia o rimette in revisione sempre. I bocciati non si
  propongono più (fuori dagli elenchi, salvo chiesti) e escono dai crediti.
- **RF-7** Crediti (B12) dagli asset esterni non bocciati.
- **RF-8** Censimento: fonte, nome, motivo, scheda; una voce per fonte (si aggiorna); riepilogo per motivo e per scheda,
  con quanti asset vecchi sono entrati per confronto.

## Fuori da qui
Spostare i file veri nelle cartelle (arriva con l'import dalle cartelle del pc2), il peso al Tavolo (RV7), chi vota (aperto).
