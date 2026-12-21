# Specifica 008: ✂ Prendi dalla fetta

**Da**: Nico, 21/12/2026 00:59-01:02 (cantiere: «molte tecniche, ognuna rende meglio in certe situazioni»; nella fetta
uno strato staccato è un anello a sé, il clic sulla sua linea lo prende intero), 00:56 («procedi con tutto, regole di
miglioramento»).

## Cosa entra

1. **Dove**: nelle fette della fase «1 · Punti», pulsante «✂ Prendi» accanto alla sensibilità. Acceso, il clic nella
   fetta non sposta il punto: prende la linea sotto il clic (entro 8 px).
2. **Come segue lo strato**: dall'anello cliccato si sale e si scende di fetta in fetta ogni 2 mm (fino a 1,2 m).
   L'anello continua dove si arriva camminando sul modello dentro la striscia fra le due fette, partendo dai triangoli
   dell'anello di prima. Si ferma quando non c'è più niente da tagliare («fine del pezzo»), quando nessun anello si
   raggiunge («l'anello finisce») o quando la lunghezza salta di più di 1,6 volte e di 2 cm («si fonde con un altro
   strato»). Si prendono anche i triangoli fra una fetta e l'altra, poi tre giri sui buchi (triangoli con due lati presi).
3. **Miglioramento rispetto al cantiere**: il cantiere sceglieva l'anello seguente per vicinanza nel piano (fino a
   12 mm). Alla fine di uno strato saltava su quello accostato (dal tubo interno a quello esterno), e sulle calotte si
   fermava prima. Camminare sul modello risolve tutti e due i casi (prove).
4. **Risultato**: si passa alla fase «0 · Colore» e i triangoli entrano nella scelta azzurra (si sommano a quella che
   c'è), col passo registrato (piano, punto, triangoli, centimetri sopra e sotto). Si ritocca e si registra come
   ogni scelta.
5. **Superficie**: è quella saldata della fase Colore; se non c'è ancora, si prepara prima, col segno d'attesa.

## Fatto quando

- Prove su forme note: due tubi uno nell'altro (si prende solo quello cliccato, intero), un tubo che si allarga di
  colpo (ci si ferma), una sfera (le calotte si seguono), un clic lontano dalle linee (niente), i vicini dei triangoli.
- Prova nella finestra sull'orco (`prove/fetta-finestra.cjs`): il guscio della pancera preso intero.
