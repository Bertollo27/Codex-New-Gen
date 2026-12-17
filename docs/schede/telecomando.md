# Telecomando e albero delle pagine

> Quando leggerla: quando si tocca la navigazione fra le pagine.

Telecomando (Nico 15-16/12/2026, `specs/012-telecomando`, `client/src/telecomando/`): la navigazione di NG, al posto
del sigillo. Colonna a sinistra che non si chiude mai del tutto: in cima il ⚙ delle impostazioni (l'unico pezzo
rimasto del sigillo), l'orologio, la barra di stato.
- **Ridotto** (226 px): orologio digitale grande (rotella sulle ore ±1 h, sui minuti ± lo scatto); il percorso acceso
  su almeno 3 **cilindri** (ambiente, pagina, sotto-pagina): rotella = gira, clic sul centro = vai, clic su un lato =
  al centro, uscendo torna il percorso acceso.
- **Aperto** (300 px, clic sulla colonna; si riduce col clic fuori o «◂ Riduci»): orologio analogico a 24 ore con le
  lancette trascinabili; le **fasce** (clic = sceglie e mostra le voci sotto, doppio clic = apre, percorso acceso
  evidenziato, clic su un passaggio acceso = torna alla sua fascia); le fasce hanno uno spazio fisso e si stringono,
  così l'orologio non si sposta.
- L'ora spostata è una **proposta** (oro): ✓ = `tempo.anteprima` e il pop-up, poi `tempo.scorri`; ✕ = azzera; ▲ ▼ =
  fascia dopo o prima. Solo avanti: indietro è la Mano del master.
- **Tab** = la schermata gemella della pagina (`tab` di `pagina.leggi`); **Maiusc+Tab** = la stessa pagina fra Officina
  e Tavolo.
- **Barra di stato** (icone della legenda ri-meteo, ri-musica, ri-tv): Meteo, Musica, Calendario portano alla loro schermata della **pulsantiera** (da progettare, per
  ambiente e momento); TV apre il **pannello libero**.
- **Pulsantiera · Musica** (al Tavolo variazioni, in Officina tool rapidi): scheda `docs/schede/suono-telecomando.md`.
- **Pannello libero** (`client/src/kit/Pannello.tsx`, kit comune: `docs/schede/kit-editor.md`), lo stesso per tutti i
  pannelli in sovraimpressione: si trascina dalla barra, si allarga dall'angolo, ricorda posizione, dimensione e modo su
  quel dispositivo; 📌 fisso, ▭ si riduce alla barra quando il cursore esce, ⇤ si nasconde nel bordo lasciando una
  striscia di 14 px; ✕ chiude.
- **Giocatori** (solo al Tavolo, solo con giocatori collegati; simulazione `tavolo.giocatori`): token, PF, Scheda,
  zaino (ri-zaino), cosa vede (ri-vista-giocatore, da collegare), connessione. Il token brilla rosso (bloccato: clic = la richiesta e il fuoco sull'entità)
  o giallo (mano alzata); il rosso vince sempre. Scheda e Zaino mettono il PG in fuoco: la Bacheca prepara la scheda e
  la bolla si apre sulla Mappa.

Albero delle pagine (14/12/2026): lo stesso dello scheletro su Penpot e della mappa di progetto, con id fissi
(`officina-atlante`, `tavolo-glifo`…), dato del banco (`navigazione.leggi`). Ogni pagina non ancora progettata mostra la
sua strada, «Da progettare», una riga su cosa sarà e il nodo della mappa di progetto (📎). L'aspetto (Storia, Officina,
Tavolo) viene dall'ambiente della pagina. La forma delle raggiere che `navigazione.leggi` dà ancora non la usa più
nessuno: esce col passaggio al back (il suo tipo sta nel core).

Storia: l'ambiente dove nasce la trama, dal breve al generico. Vuoto, in road map.
