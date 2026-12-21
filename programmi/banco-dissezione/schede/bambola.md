# Scheda: bambola di riferimento

**Cosa fa.** Porta nel Banco le bambole di riferimento (file RIF), ne sceglie una per ogni modello e la mostra accanto
al modello nella posa del suo scheletro. Specifica 011.

**Come è fatto.** `src/bambola/rif.ts` (funzioni pure: lettura del file, gruppi, perni, punti a riposo, posa a catena);
`src/bambola/riferimenti.ts` (Node: riferimenti nei dati del Banco, voce «bambola»); porta `banco:porta-bambola` e
azioni `banco.riferimenti`, `banco.riferimento`, `banco.bambola`; `src/pagina/bambola.ts` (scelta, accanto, posa).

**Dati.** `<dati del Banco>\riferimenti\RIF-0001-v1.json` ecc. (copie dei file portati). Voce «bambola» nel fascicolo.

**Limiti.** Le mani della bambola restano a riposo finché non arrivano le mani. Nessuna bambola nel programma: al primo
uso il master porta le sue (sul pc2: `D:\NG-3D\riferimenti\umanoidi\`).

**Prove.** `test/bambola.test.ts` (4, bambola finta in `test/bambola-finta.ts`) e `prove/bambola-finestra.cjs`.

**Misure (21/12, orco nel container).** Le due bambole portate e scelte senza errori; la scelta resta riaprendo. Con uno
scheletro pulito (braccia in T) la bambola prende la stessa posa accanto all'orco e la camera abbraccia tutti e due la
prima volta. Lo scheletro dalle foto dell'orco fatto nel container (swiftshader) è povero (11 punti, alcuni capovolti):
la bambola lo segue fedelmente, quindi per guardarne la posa la prova usa uno scheletro pulito.
