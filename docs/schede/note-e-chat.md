# Note e chat con Claude

> Quando leggerla: quando si tocca il pannello delle note o si leggono le note di Nico dal pc2.

Ogni pagina ha in alto il bottone «Note»: apre il pannello libero del kit comune (si sposta, si allarga e si riapre dove
lo hai lasciato: `docs/schede/kit-editor.md`) con le note e la chat con Claude su quella pagina, per la
fase in cui Nico prova una pagina con le simulazioni (passo 6 della strada). Azioni `nota.lascia`, `nota.elenco`,
`nota.fatta` (simulazione `client/src/simulazioni/note.ts`); le note stanno in `dati/banco/note.json`, che Claude
legge dal pc2. Le note lasciate prima sui tasselli di Plasma restano e si vedono sulla loro pagina.

Decisione di Nico del 16/12/2026 (conversione a VibeRight): Plasma, cioè disporre tasselli, bottoni e francobolli
dentro il programma e plasmare il sigillo, è stato tolto; restano solo note e chat legate alle demo. Lo scheletro delle
pagine sta su Penpot e le demo sono pagine fuori dal repository. Lo stato di prima è nel ramo `archivio/pre-viberight`.
