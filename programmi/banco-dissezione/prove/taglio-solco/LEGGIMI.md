# Taglio nel solco (prova)

Separa un pezzo da un modello 3D in blocco unico seguendo il solco fra il pezzo e il suo vicino. Nato sullo stivale
sinistro di Harley (21/12/2026). Nico: «così com'è perfetto»; se funziona ovunque diventa il metodo predefinito a catena.
**Finora è riuscito su un solo pezzo.**

Serve Python con numpy, scipy e pillow. Il modello lo legge `riconoscitore-zone/riconoscitore/scansione/gltf.py`
(o la cartella nella variabile `RICONOSCITORE`): .glb o .gltf, triangoli nell'ordine del Banco.

## Ingressi

- **modello** e **uscita** (percorso senza estensione).
- **Le due indicazioni**: `--dentro` = una zona sicuramente nel pezzo, `--fuori` = una zona sicuramente nel vicino. Sono
  scatole di coordinate `x0,x1,y0,y1,z0,z1` (vuoto = senza limite); conta il centro del triangolo. In metri, Z in alto,
  base del modello a z = 0, faccia verso -Y, x positiva = sinistra della figura. In mezzo va lasciata la fascia col solco.
- Per la catena: `--dentro-file` e `--fuori-file`, un byte per triangolo del modello (diverso da 0 = seme), per esempio
  i triangoli più sicuri della scansione a pezzi. Provati solo sul modellino finto.
- `--regione`: la scatola su cui lavorare. Il seme «fuori» deve chiudere tutte le vie d'uscita dal pezzo.

## Parametri

| Parametro | Valore | Che cosa fa |
|---|---|---|
| `--forza` | 6 | quanto il taglio cerca il solco (0 = solo la linea più corta) |
| `--giri-normali` | 3 | quanto si liscia la superficie prima di cercare il solco |
| `--giri-bordo` | 8 | quanto si liscia la linea del bordo |
| `--quota-base` | 0 | Y minima del modello originale, per rimettere il pezzo alla sua quota |

## Come è andata su Harley

```
python taglio_solco.py ABYYSAL_HARLEYQUEEN.glb stivale --regione "0.2,,,,,0.45" --dentro "0.2,,,,,0.12" --fuori "0.2,,,,0.30," --quota-base -0.9503551125526428 --nome "Stivale sinistro"
```

Harley è alta 1,90 m: 950.377 triangoli, tutti attaccati. Dentro = tutto sotto i 12 cm da terra; fuori = tutto sopra i
30 cm. Risultato: 12.500 triangoli (12.897 dopo la divisione del bordo), una parte, un bordo aperto; il bordo si scosta
dal solco di 0,4 mm in media e 2,5 al massimo. Questi numeri vengono dai due script originali, che questo file riunisce
con gli stessi calcoli; il file unico non è ancora stato rilanciato su Harley.

## Leggere l'esito (`uscita.json`)

- `solco_bordo`: su Harley 0,75 / 1,12 / 1,56. Vicino a 0 = il bordo non sta in un solco, da guardare.
- `parti` e `bordi_aperti`: per uno stivale 1 e 1.

## Limiti

- Dove il solco non c'è (stoffa aderente, disegno solo dipinto) taglia dove la linea è più corta. Il colore non si usa.
- Il pezzo è un guscio senza spessore, aperto dove è stato tagliato. Con più materiali prende la trama del primo.
- `foto.py` del riconoscitore fa foto speculari (destra e sinistra scambiate): non usarlo per le foto da mostrare.
