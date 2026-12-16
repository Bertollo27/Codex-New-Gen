# Sigillo e albero delle pagine

> Quando leggerla: quando si tocca la navigazione fra le pagine.

Sigillo (`client/src/Sigillo.tsx`): cerchio di ceralacca, interfaccia unica fra le schermate. Al centro il ⚙, che apre le impostazioni al centro dello schermo (ancora vuote). Aperto, il cerchio si ingrandisce in fasce di sezioni: primo giro Storia, Officina, Tavolo, poi i sottogruppi fino a 5 giri. Le sezioni chiuse mostrano il simbolo, l'aperta prende più spazio e scrive il nome. Col mouse si apre entrando nell'«area di apertura» e segue il percorso del cursore; sul telefono va a tocchi. Albero e forma sono dati del banco: quelli plasmati da Nico prima del 16/12/2026 restano validi; da quando Plasma è stato tolto si cambiano solo come dati. Storia, Officina e Tavolo non si tolgono.

Albero delle pagine (14/12/2026): lo stesso dello scheletro su Penpot e della mappa di progetto, con id fissi (`officina-atlante`, `tavolo-glifo`…). Ogni pagina non ancora progettata mostra la sua strada, «Da progettare», una riga su cosa sarà e il nodo della mappa di progetto (📎). L'aspetto (Storia, Officina, Tavolo) viene dall'ambiente della pagina.

Storia: l'ambiente dove nasce la trama, dal breve al generico. Vuoto, in road map.
