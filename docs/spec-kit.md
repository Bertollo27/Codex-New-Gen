# Spec Kit nel progetto

Aggiunto il 14/12/2026 su richiesta di Nico. [Spec Kit](https://github.com/github/spec-kit) (GitHub, licenza MIT) è un insieme di comandi per Claude Code che porta un lavoro dalla specifica al codice in passi ordinati: specifica → piano → compiti → codice. Versione installata: **1.5.0** (`specify-cli`), integrazione `claude`, script in Python.

## Cosa c'è nel repository
- `.claude/skills/speckit-*/`: i comandi per Claude Code (`/speckit-constitution`, `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge`). Funzionano in ogni sessione aperta su questo repository, nel cloud e sul pc2.
- `.specify/memory/constitution.md`: la «costituzione», cioè le regole già decise del progetto (riprese da `AGENTS.md`, dal libro delle regole e da `docs/metodo.md`, nessuna regola nuova). Ogni piano viene controllato contro questi principi. Quando cambia una regola in `AGENTS.md`, nel libro delle regole o in `docs/metodo.md`, si aggiorna anche qui nella stessa PR.
- `.specify/templates/`, `.specify/scripts/`, `.specify/workflows/`: modelli e script di Spec Kit, da non modificare a mano (si rigenerano con l'aggiornamento).
- `specs/NNN-nome/`: nasce col primo `/speckit-specify`; una cartella numerata per ogni lavoro, con `spec.md`, `plan.md`, `tasks.md`.

## Dove entra nel metodo
Spec Kit non cambia il metodo di Nico (`docs/metodo.md`): lo segue.
1. Mappa, scheletro Penpot e demo restano come sono: le idee si discutono lì.
2. All'arrivo di una richiesta nuova di sviluppo (Nico 15/12, regola M26 del Doc Regole NG), già in progettazione accanto al nodo della Mappa di progetto, `/speckit-specify` scrive in `specs/` cosa chiede Nico e perché (niente tecnica) e `/speckit-clarify` raccoglie i dubbi in un blocco unico. Dopo l'approvazione della pagina la specifica si aggiorna con quello che è stato approvato; solo allora partono piano, compiti e codice.
3. `/speckit-plan` decide come farlo nel programma (pagina + simulazione, oppure processo vero nel back coi pezzi del Codex di prima) e controlla la costituzione.
4. `/speckit-tasks` divide il lavoro in compiti piccoli; `/speckit-implement` li esegue; `/speckit-converge` controlla cosa manca.
5. La PR porta insieme la cartella `specs/` e il codice, con `npm test` e `npm run typecheck` verdi.

`/speckit-clarify` è obbligatorio per le richieste nuove (punto 2); `/speckit-analyze` (coerenza fra specifica, piano e compiti) resta facoltativo. Le domande a Nico seguono le regole di sempre: un blocco unico, in italiano.

## Requisiti e note
- Gli script girano con `python3`. Nel cloud c'è già. Sul pc2, se `python3` non risponde, si usa il Python di Windows: le sessioni lo sostituiscono con `python` o `py -3`.
- Lo stato locale (`.specify/feature.json`, il lavoro in corso su quel PC) resta fuori da git (`.specify/.gitignore`).

## Aggiornare Spec Kit
Serve `uv` (https://docs.astral.sh/uv/). Da una sessione nel repository:

```bash
uv tool install --force specify-cli==<versione>
specify init --here --force --non-interactive --integration claude --script py
```

Poi controllare con `git diff` che la costituzione non sia stata toccata (se sì, ripristinarla) e aggiornare qui la versione.
