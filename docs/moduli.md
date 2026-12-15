# Moduli esterni e manifesto per l'installer

Formato concordato il 15/12/2026 fra i thread «Ordinare la libreria 3D di NG su D» e «Rivedere le
regole per Codex NG». La regola che lo rende obbligatorio (A40/A41 nel Doc «Regole NG») aspetta il
sì di Nico: finché non arriva, questo file descrive solo il formato.

## Idea

NG deve poter diventare un programma pronto da installare. Ogni componente esterno al codice
(programma, componente aggiuntivo, libreria di asset, modello) è un **modulo** con un manifesto
`modulo.json` nella sua cartella. Un elenco `moduli.json` alla radice dell'ambiente nomina i
moduli: l'installer legge solo quello, quindi ciò che non è elencato non entra.

## Tre modi di consegna

- **dentro**: piccolo e ridistribuibile, viaggia nell'installer.
- **scaricato**: ridistribuibile ma pesante. L'installer lo scarica dal sito ufficiale e
  controlla `sha256` (esempio: Blender).
- **a-cura-del-master**: si compra, o la licenza non permette di ridistribuirlo. Nel manifesto
  ci sono solo il link e il modo di configurarlo (esempio: ArmorPaint).

## Campi di `modulo.json`

| Campo | Contenuto |
|---|---|
| `codice` | codice fisso, non cambia se il modulo si rinomina o si sposta (es. `PRG-0001`) |
| `nome` | nome leggibile |
| `gruppo` | famiglia di moduli (es. «3D e animazioni») |
| `necessita` | `obbligatorio` oppure `facoltativo` |
| `consegna` | `dentro`, `scaricato` oppure `a-cura-del-master` |
| `versione` | versione esatta, mai «ultima» |
| `peso_mb` | peso su disco una volta installato |
| `licenza` | `{ nome, url, ridistribuibile, credito }` |
| `fonte` | pagina ufficiale |
| `url_scarico`, `sha256` | solo con consegna `scaricato` |
| `dipende_da` | codici di altri moduli |
| `installa` | passi in ordine (scompatta, copia, comando) |
| `configura` | passi in ordine (es. attiva Ucupaint nel Blender portabile) |
| `verifica` | `{ comando, esito_atteso }`. Vale anche per i moduli a cura del master: l'installer controlla che ci siano e che siano configurati; se mancano lo dice, senza bloccare quelli facoltativi |
| `usato_da` | nomi delle azioni o degli editor del catalogo che lo usano: un modulo che nessuno usa non entra |

## Esempio

```json
{
  "codice": "PRG-0001",
  "nome": "Blender",
  "gruppo": "3D e animazioni",
  "necessita": "obbligatorio",
  "consegna": "scaricato",
  "versione": "4.5.15 LTS",
  "peso_mb": 900,
  "licenza": { "nome": "GPL-3.0", "url": "https://www.blender.org/about/license/", "ridistribuibile": true, "credito": "Blender Foundation" },
  "fonte": "https://www.blender.org",
  "url_scarico": "https://download.blender.org/release/Blender4.5/blender-4.5.15-windows-x64.zip",
  "sha256": "…",
  "dipende_da": [],
  "installa": ["scompatta lo zip in programmi/blender", "crea la cartella portable"],
  "configura": ["installa e attiva ADD-0001 Ucupaint", "attiva Rigify"],
  "verifica": { "comando": "blender --background --python-expr \"import bpy; print(bpy.app.version_string)\"", "esito_atteso": "4.5.15" },
  "usato_da": ["editor-manichini"]
}
```

## Dove si usa oggi

Il primo ambiente con i manifesti è `D:\NG-3D`, l'ambiente della filiera 3D e animazioni sul pc2
(guida in `D:\NG-3D\LEGGIMI.md`).
