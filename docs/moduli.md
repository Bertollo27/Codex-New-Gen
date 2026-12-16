# Moduli esterni e manifesto per l'installer

> Parole (Nico 16/12/2026, `docs/cantieri.md`): qui si parla dei **programmi esterni** che NG lancia e dei loro
> manifesti `SIS-`/`PRG-`. «Modulo» da ora indica un cantiere di NG (`moduli/<nome>/modulo.json`).

Formato concordato il 15/12/2026 fra i thread «Ordinare la libreria 3D di NG su D» e «Rivedere le
regole per Codex NG». Le regole che lo rendono obbligatorio (A40, A41 e A46 nel Doc «Regole NG») sono
state approvate da Nico il 16/12/2026. A41: nella cartella del programma e nell'installer entra solo il necessario,
compreso il codice ufficiale del back; demo e simulazioni restano fuori dall'installer.

**Struttura passo passo (A46, Nico 15/12/2026).** L'installer non si rigenera a ogni unione. Si tiene invece pronta,
insieme al programma, la struttura che lo reggerà: `installazione/moduli.json` (l'elenco) e
`installazione/moduli/<codice>.json` (un manifesto per ogni programma esterno che NG usa davvero). Quando il back
comincia a lanciare un programma nuovo, il suo manifesto entra nella stessa PR. `test/installazione.test.ts` lo
controlla: elenco e manifesti coincidono, campi validi, versione mai «ultima», ogni `usato_da` è un'azione vera del
catalogo, e ogni file di `server/` che lancia un programma (usa `node:child_process`) è in un `chiamato_da`.
L'installer vero si costruisce alla fine.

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
| `chiamato_da` | solo per i programmi lanciati dal back: i file di `server/` che li lanciano |

Codici: `SIS-` per i programmi di sistema che il back lancia (in `installazione/` del repository); `PRG-`, `ADD-`
e gli altri prefissi per le filiere esterne come `D:\NG-3D`, che hanno il loro indice. Finché l'installer non si
monta, per i programmi di sistema la versione può essere la minima che il back regge (`>=22.18`); si fissa quella
esatta quando si monta l'installer.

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

Nel repository: `installazione/` (programmi di sistema lanciati dal back).

Fuori dal repository, il primo ambiente con i manifesti è `D:\NG-3D`, l'ambiente della filiera 3D e animazioni sul pc2
(guida in `D:\NG-3D\LEGGIMI.md`).
