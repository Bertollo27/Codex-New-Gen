# Temi e movimento dell'interfaccia

> Quando leggerla: prima di dare colori, caratteri, cornici, ombre o animazioni a un pezzo dell'interfaccia.

Deciso da Nico il 17/12/2026. Tre temi fin dalla versione base, decisi nella vetrina https://claude.ai/artifact/6EK1cEixqSx3qsCFXu2JSR:
**Cornici RPG** (tema guida: si ottimizza su questo), **Pergamena** (collaudo sempre acceso, molto diverso dal guida),
**Fantascienza** (il terzo). Lanterna resta lo stile di TV e telefoni.

- Un tema cambia solo la **pelle**, mai la disposizione. I token stanno in `kit/temi.css` (`--t-…`): colori, caratteri,
  cornici (anche a nove fette e angoli tagliati), ombre, sfocatura, durate e curve. I pezzi del kit usano solo i token,
  mai colori scritti a mano; ogni tema dà tutti i token del guida (`test/kit.test.ts`).
- **Leggero** (`data-leggero`): il posto per telefono e PC deboli, niente sfocature, ombre semplici, animazioni corte.
- Scelta: Impostazioni › Tema, su questo dispositivo (`ng.tema`, `ng.leggero`); diventerà uno strato dello stile dato
  dal server. I caratteri (Google Fonts, licenza OFL, dentro il programma) si caricano solo col loro tema.
- Seguono il tema (restyling del 17/12, demo https://claude.ai/artifact/SgoELWsnJ6XnC1uYqKpPuF): la cornice del
  programma, il telecomando (stessa forma, pelle dal tema), tasti, campi, titoli, pannello libero, Ctrl+K, impostazioni,
  avvisi e l'ingresso. Le pagine scritte prima usano gli alias brevi (`--fondo`, `--pannello`…) che ora puntano ai token.

## Pagine nuove: lo stile arriva da solo

Una pagina nuova **non sceglie colori**: usa i pezzi comuni (tasti, campi, `Pannello`, avvisi) e i token `--t-…` e
`--a-…`. Così prende da sola tema, ambiente, bordo e Leggero. Un colore scritto a mano si ammette solo per un
**significato** (stato verde/arancio/rosso, il viola dell'IA) o per il **contenuto di una scena** (la carta della
mappa, la pianta del Luogo): la scena è contenuto, non interfaccia.

Il controllo è `test/colori.test.ts`: conta i colori scritti a mano in `client/src/` (fuori da `kit/` e
`simulazioni/`) e salta le righe con un commento «significato» o «scena». Le pagine di prima hanno il loro conto in
`test/colori-debito.json`, che **può solo scendere**: un colore nuovo fa fallire le prove.

## Gli ambienti e il bordo della pagina

Deciso da Nico il 17/12/2026: Storia, Officina e Tavolo si riconoscono già **dal bordo della pagina**. Token d'ambiente
in `kit/ambienti.css` (tema × ambiente): `--a-col` (viola, azzurro, oro), `--a-fondo` e `--a-tinta`. Il bordo è
`kit/Bordo.tsx`, montato una volta nella cornice del programma (`data-amb` sulla `.ng`): uno strato **solo nei
margini**, senza clic, sotto il telecomando e i pannelli. La pagina lascia libera la fascia (16 px).

| Ambiente | Comunica | Bordo (Cornici RPG) | Luce e movimento |
|---|---|---|---|
| Storia | il tempo lungo del racconto | filetto d'oro miniato, racemi agli angoli, taglio delle pagine | ferma; entrando si gira la pagina |
| Officina | costruire, misurare, preparare | righelli d'ottone graduati, squadre, cornice di ferro | fredda; entrando scorrono i righelli |
| Tavolo | si gioca adesso | legno scuro, torcia ai margini | respira piano; rossa e veloce con `data-stato="scontro"` |

Pergamena: margini a matita, carta bruciacchiata con la brace, filetto rosso e nero da manoscritto. Fantascienza:
griglia da progetto, linee di scansione ambra, archivio col tempo ai margini. Leggero e «riduci movimento»: il bordo
resta (è un'informazione) ma fermo.

## Movimento

CSS e View Transitions prima di tutto (`transizione()` in `kit/movimento.ts`), AutoAnimate per gli elenchi che
cambiano (`useElencoAnimato`, già sulle Note), Motion (`kit/moto.ts`, ≈30 KB, solo nelle pagine che lo usano) per i
movimenti che seguono la mano. Durate e curve sempre dai token (`durata()`). Niente GSAP (clausola Webflow), Animate.css
(licenza Hippocratic) o React Bits (Commons Clause).

