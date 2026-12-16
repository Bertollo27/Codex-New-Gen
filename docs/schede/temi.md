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
- Oggi seguono il tema il pannello libero e Ctrl+K; il resto delle pagine passa ai token man mano che si ottimizza
  l'interfaccia sul tema guida.

## Movimento

CSS e View Transitions prima di tutto (`transizione()` in `kit/movimento.ts`), AutoAnimate per gli elenchi che
cambiano (`useElencoAnimato`, già sulle Note), Motion (`kit/moto.ts`, ≈30 KB, solo nelle pagine che lo usano) per i
movimenti che seguono la mano. Durate e curve sempre dai token (`durata()`). Niente GSAP (clausola Webflow), Animate.css
(licenza Hippocratic) o React Bits (Commons Clause).

