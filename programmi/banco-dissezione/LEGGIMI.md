# Banco di Dissezione (PRG-0010)

Programma a sé per Windows che smonta i modelli 3D esterni in scheletro, pezzi, strati e materiali. È la versione
**definitiva** del Banco; il Banco nel browser è il **cantiere**. Istruzioni per chi ci lavora (persona o assistente).

Il Banco segue il metodo **VibeRight** (skill `viberight`): comandamenti, regole e passaporto stanno lì e non si
copiano qui. Si apre il mestiere che serve (`rifinisci` per ogni pezzo che arriva dal cantiere).

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e centimetri |
| Dominio | Smontare modelli 3D esterni (umanoidi per primi) in scheletro, pezzi, strati e materiali, con passi scriptati alternati al controllo di Nico, in modo replicabile |
| Linguaggio e piattaforma | TypeScript su Node, programma desktop per Windows con installatore .exe, PC di Nico |
| Cantiere e definitivo | **Cantiere** = il Banco nel browser (artifact, la frontiera di sviluppo di Nico, scritto dal suo thread). **Definitivo** = questo programma: entra solo ciò che Nico ha validato nel cantiere, riscritto pulito, un pezzo alla volta (Nico 20/12/2026) |
| Slegato da NG | Vive nella cartella `programmi/` del repository di NG (Nico 20/12 21:19, come il riconoscitore PRG-0009) ma non importa nulla da NG né NG da lui (Nico 20/12 21:11: anche NG nel browser è un cantiere); si parlano solo con file (`.banco.json`) |
| Macchina di collaudo | pc2 (GTX 1060 6 GB, 16 GB RAM, Windows 10) |
| Obiettivi | clic che risponde entro 0,1 s, azioni entro 0,2 s, lavori lunghi col segno d'attesa e in sottofondo; righe per file max 400 |

## Regole di sempre

- La pagina disegna e chiama azioni per nome da un solo punto; la logica sta nel programma (`src/archivio/`, poi i pezzi).
- Ogni dato calcolato si salva **una volta** nel fascicolo del modello, con la sua firma (ingressi, versione del calcolo,
  parametri, impronta dei dati): niente salvataggi nella pagina, niente ricalcoli inutili.
- Il modello si riconosce dall'impronta del contenuto, mai dal nome del file.
- Ogni errore ha un codice fisso (`src/archivio/errori.ts`); nessun errore ingoiato.
- Ogni pezzo nuovo: specifica in `specifiche/`, prove sul vero (caso normale, limite, errore), scheda in
  `schede/`, passaporto verde.
- Asset esterni solo con licenza ammessa e credito; modelli di studio di Nico mai nel repository.
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

Dalla cartella `programmi/banco-dissezione`: `npm ci`, poi `npm test` e `npm run typecheck`.

## Cosa c'è

| Pezzo | Stato | Dove |
|---|---|---|
| Archivio dei fascicoli (salvataggio, firme, catena, cancelli, ponte col cantiere) | rifinito, prove verdi | `src/archivio/`, `specifiche/001-fascicolo.md`, `schede/archivio.md` |
| Finestra del programma e installatore | da fare | |
| Scheletro dalle foto | da fare (primo pezzo validato) | |
