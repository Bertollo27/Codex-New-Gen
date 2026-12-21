# Specifica 011: la bambola di riferimento e la bambola accanto

**Da**: Nico, 19/12/2026 11:20 (RIF-0001 riferimento ufficiale femminile), 15:08 (bambola comparativa accanto al
modello, nella stessa posa del suo scheletro), 18:18 (RIF-0002 v2 maschile), 20/12 01:42 (donna o uomo per ogni
modello); 21/12 00:56 («procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Le bambole non stanno nel programma**: la licenza del modello di partenza (Ball Joint Doll) è ancora da chiarire.
   Il master le porta con «📥 Porta una bambola…» (fase «1 · Punti»): il Banco controlla il file RIF (codice, pezzi,
   giunti, gruppi che servono) e lo copia nei suoi dati, `riferimenti/<codice>-v<versione>.json` (BD-0021 se il file
   non va). Lo stesso file due volte non cambia niente; una versione nuova sta accanto alla vecchia.
2. **Ogni modello ha la sua bambola**: voce «bambola» del fascicolo (chiave, codice, versione, nome, impronta del file).
   Se il modello non ne ha ancora una, prende la prima del Banco. Lo «spezzato» (e quindi strati, gusci, pelle) dipende
   anche da lei: cambiare bambola li rimette «da rifare».
3. **Lettura** (funzioni pure, `src/bambola/rif.ts`): assi del Banco (Y su, faccia verso +Z), gruppi rigidi dal nome
   del pezzo (dita e palmo con la mano), perno di ogni gruppo dal suo giunto, volume e baricentro; i 19 punti dello
   scheletro sulla bambola a riposo (cima, testa, naso; per lato spalla, gomito, polso, anca, ginocchio, caviglia, collo
   del piede, punta), come il cantiere.
4. **Accanto al modello** (👁 Accanto, si ricorda): la bambola nella posa dello scheletro del modello, ogni gruppo girato
   sul suo osso a catena (bacino e petto dai telai di anche e spalle), coi suoi punti e le sue ossa. Senza anche e spalle
   resta a riposo. Si rimette in posa a ogni ritocco di un punto.
5. **Miglioramento rispetto al cantiere**: il cantiere leggeva le bambole da file dentro la pagina e ricordava la scelta
   nella memoria del browser; qui stanno nei dati del Banco, controllate, e la scelta è nel fascicolo, dentro la catena.

## Fatto quando

- Prove pure su una bambola finta di scatole: assi, gruppi, perni, errori del file; punti a riposo; posa (a riposo i
  perni restano, con lo scheletro girato di 90° braccio, gamba e viso seguono).
- Prove del Banco: porta, elenco, lettura, errori, scelta per modello nella catena; catena «spezzato» dietro scheletro e
  bambola.
- Prova nella finestra (`prove/bambola-finestra.cjs`) sull'orco con RIF-0001 e RIF-0002 v2 (dai file del cantiere, fuori
  dal repository).

## Fuori (per ora)

- Mani e dita della bambola nella posa (con le mani, pezzo 5).
- «✋ Segna a mano», spezzato, grossezza, «✓ Approva il manichino» (pezzi seguenti).
