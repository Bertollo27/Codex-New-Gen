# Specifica 003: scheletro dalle foto

**Da**: Nico, 19/12/2026 14:46-14:48 (cantiere: «solo punti e linee, come la motion capture di un video»), 20/12
04:34 (dentro la pagina, per ogni modello), 13:47 («📷 Parti da qui»); 21/12 00:56 (via al Banco definitivo: «procedi
pure con la programmazione di tutto ma applica le regole di miglioramento»).

## Cosa entra

1. **Foto**: una finestra nascosta del programma (l'**officina**) fotografa il modello con le sue texture su fondo bianco
   da 9 angoli attorno al davanti (−75…75°). Se in una foto il riconoscitore non vede la figura, riprova più vicino o
   più lontano e poi a 5° di distanza (Harley di fronte ha il bastone davanti al corpo).
2. **Pose**: in ogni foto MediaPipe Pose Landmarker heavy (Apache 2.0, modello scaricato alla fonte con impronta fissa,
   `risorse.json`) riconosce i punti del corpo.
3. **Davanti**: «🎥 Scheletro dalle foto» lo sceglie da sé (fra davanti e dietro vince la foto dove il viso si vede
   meglio); «📷 Parti da qui» usa la vista che Nico ha nella finestra.
4. **Punti 3D**: il programma (non l'officina) incrocia i raggi delle viste fra −50° e 50° con visibilità ≥ 0,5, pesati
   con la visibilità, e toglie la vista che sbaglia di più finché tutte stanno entro 5 cm (ne restano almeno 2). La
   cima della testa si stima dalle orecchie (il copricapo può coprirla). 16 punti, coordinate del file del modello.
5. **Salvataggio**: voce `scheletro_foto` del fascicolo, versione del calcolo `1`, con le regole, il davanti, il
   riconoscitore e gli angoli nella firma. Il formato dei dati è quello del cantiere (`foto` nel `.banco.json`).
   Riaprendo il modello lo scheletro si rilegge, non si ricalcola.
6. **Errori**: officina che non si apre, si ferma o non finisce in 5 minuti (BD-0016); meno di 8 punti = nessuna figura
   umana (BD-0017), con l'invito a girare il modello e usare «📷 Parti da qui».

## Fatto quando

- Prove con camere vere di three.js attorno a uno scheletro noto: foto perfette (meno di 1 mm), una vista sbagliata
  scartata, punto visto da una sola vista assente, rumore di qualche pixel (meno di 1 cm di media), raggi paralleli,
  salvataggio nel fascicolo ed errori.
- Prova sul vero (`prove/scheletro-vero.cjs`) su Harley contro lo scheletro che Nico ha approvato: non peggio del
  cantiere.
