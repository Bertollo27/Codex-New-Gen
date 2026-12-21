# Strumenti per animazioni ed effetti (ricerca del 21/12/2026)

Richiesta di Nico 21/12: cercare gli strumenti più utili per fare animazioni ed effetti e importarli. Criterio: licenza
che permette la **vendita** del programma (MIT, Apache, CC0, CC BY col credito); niente uso solo non commerciale.

| Strumento | Cosa dà | Licenza | Scelta |
|---|---|---|---|
| three.quarks 0.18 | Motore di particelle per three (emettitori, colore e misura nel tempo, forze, rumore, scoppi), veloce a lotti | MIT | **Importato** (0.3.0): formato `particelle-ng/1` |
| three.quarks-editor | Editor visuale delle particelle di three.quarks | MIT | Da riprendere quando il banco crea effetti |
| BVHLoader di three | Legge i mocap .bvh | MIT (three) | **Importato** (0.3.0) |
| CMU Graphics Lab Motion Capture | ~2500 movimenti veri registrati (camminate, corse, lotte, balli) in .bvh/.amc | «libero per ogni uso», anche commerciale | Da scaricare sul pc2 per studio e riferimento |
| Quaternius Universal Animation Library 1 e 2 (Standard) | ~120 animazioni umanoidi pronte (camminate, corse, attacchi, salti, morti) su scheletro umanoide, .glb | CC0 | Da scaricare sul pc2 in `D:\NG-3D\movimenti\umanoidi` |
| @pixiv/three-vrm e three-vrm-animation 3.6 | Modelli VRM 1.0 (decisi da Nico per gli umanoidi) e animazioni .vrma riusabili su ogni VRM | MIT | Prossimo passo, quando ci sono i primi VRM nostri |
| three-nebula 13 | Altro motore di particelle | MIT | Scartato: three.quarks è più completo e più vivo |
| Effekseer | Editor e motore di effetti molto ricco | MIT | Valutare per gli effetti complessi (ha un runtime web) |
| Theatre.js | Linea del tempo e chiavi d'animazione | core Apache-2.0, **studio AGPL** | Scartato: lo studio AGPL non va in un programma venduto |
| Mixamo | Animazioni pronte | uso nei propri lavori, **non ridistribuibili** | Scartato |
| Bandai Namco Research Motion | Mocap di qualità | **solo non commerciale** | Scartato |

Le animazioni «posa» e «camminata» degli archetipi 0 erano una prova rapida fatta a mano (script `anima.py`), non
un riferimento di qualità.
