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

## Errori

MV-0004 effetto non valido.
