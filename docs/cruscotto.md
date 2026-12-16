# Il cruscotto dei cantieri

> Quando leggerlo: dopo aver unito una PR in un cantiere o in un distretto.

Una pagina mostra tutta NG per distretti e cantieri: cosa si fa ora, quanto manca, le demo vive e i thread che le
curano (https://claude.ai/artifact/5v7nkbLrrujVfoypdvvTL5, collegamento «Cantieri di NG» sul desktop del pc2). La
tengono aggiornata **i thread stessi**, niente controlli a orario:

- nella stessa PR che cambia il lavoro il thread aggiorna nel `modulo.json` del cantiere `adesso` e `demo`, e in
  `flusso.md` lo stato dei passi;
- una demo che Nico scarta si toglie dall'elenco; l'artifact si cancella solo con la sua conferma;
- il distretto scrive in `coordinatore` il thread che lo coordina; un thread nuovo che prende il coordinamento lo
  riscrive nella sua prima PR;
- la percentuale di un cantiere viene dai passi del suo `flusso.md`: fatto vale 1, in corso ½, il resto 0. Senza
  passi è una stima dallo stato del manifesto, segnata come tale;
- dopo l'unione lo stesso thread rilancia il generatore e ripubblica la pagina: `git fetch origin`, poi
  `python3 /mnt/project-files/anteprime/cruscotto-cantieri/cruscotto.py /home/user/codex-new-gen` e la
  pubblicazione dei file di quella cartella sull'artifact `27cf2880-664c-4b38-b675-f2f2d256fed2`.
