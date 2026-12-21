# Scheda · Effetti grafici effetto-ng/1 (0.1.0)

Un effetto è un file `<nome>.effetto.json`: un piano e uno shader GLSL. Il formato è piccolo apposta, per far
vedere a Nico gli effetti presto; l'editor vero degli effetti (demo del 14-17/12) resta un pezzo futuro.

```json
{ "formato": "effetto-ng/1", "nome": "Fuoco da campo", "descrizione": "…",
  "forma": "lato", "misura": [1, 1.4], "ciclo": 3, "fusione": "somma",
  "colori": { "uCaldo": "#ffd27a" },
  "parametri": { "uAltezza": { "valore": 0.75, "min": 0.2, "max": 1, "nome": "Altezza" } },
  "frammento": "void main() { … gl_FragColor = …; }", "credito": "…" }
```

- `forma`: `terra` (piano a terra, visto dall'alto: cerchi, onde, nebbie) o `lato` (in piedi, girato verso chi guarda
  attorno all'asse in su: fuoco, aure). `misura` in metri; `ciclo` in secondi (per la barra del tempo).
- `fusione`: `somma` = luce che si aggiunge; `normale` = velo che copre.
- Uniformi: `uTempo` (secondi, orologio del tavolo), `uIntensita` (sempre, 0-2), i `colori` (vec3) e i `parametri`
  (float, con cursore), nomi `uMaiuscola…`; al massimo 8 colori e 8 parametri.
- Preludio fisso davanti al frammento: `varying vec2 vUv`, `caso(vec2)`, `rumore(vec2)`, `fbm(vec2)` (5 ottave),
  `polare(vec2 uv)` → (raggio 0-1 dal centro, angolo 0-1).
- Shader rotto: avviso in pagina con il messaggio del compilatore.
- Esempi in `esempi/effetti/` (scritti da noi): fuoco, cerchio magico, onda d'urto, nebbia bassa.

## Particelle (particelle-ng/1, dalla 0.3.0)

File `<nome>.particelle.json`, disegnato da three.quarks (MIT) nella pagina; il banco lo controlla in
`src/laboratorio/particelle.ts`. Lingua nostra corta, che la pagina traduce:

```json
{ "formato": "particelle-ng/1", "nome": "Scintille", "durata": 1.5,
  "forma": { "tipo": "cono", "raggio": 0.05, "angolo": 40 }, "altezza": 1,
  "vita": [0.4, 0.9], "velocita": [2, 4.5], "misura": [0.02, 0.04], "colore": ["#ffd27a", "#ff9a3c"],
  "emissione": 8, "scoppi": [{ "t": 0, "quante": 60 }],
  "coloreNelTempo": [[0, "#fff3c4", 1], [1, "#c4320a", 0]], "misuraNelTempo": [[0, 1], [1, 0.3]],
  "gravita": 6, "rumore": 0, "fusione": "somma" }
```

- `forma.tipo`: `punto`, `cono` (verso l'alto, `angolo` in gradi), `sfera`, `cerchio` (disco a terra che spara in su).
- `vita` (s), `velocita` (m/s), `misura` (m): un numero o [minimo, massimo], a caso fra i due.
- `emissione` al secondo e/o `scoppi` nel giro di `durata` secondi; almeno uno dei due.
- `coloreNelTempo` [posizione 0-1, colore, opacità] e `misuraNelTempo` [posizione, fattore]: da 2 a 8 tappe.
- `gravita` m/s² verso il basso (negativa = salgono); `rumore` 1 = ondeggiare leggero.
- Esempi: scintille, fumo, faville del falò, polvere magica.

## Errori

MV-0004 effetto o particelle non validi.
