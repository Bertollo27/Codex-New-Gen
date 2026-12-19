// SIMULAZIONI del modulo Mondo 3D (metodo di NG, passo 6 della strada): i processi provvisori delle pagine in prova,
// con lo stesso nome e la stessa forma dell'azione vera che li sostituirà. Le pagine non le vedono: le chiede
// client/src/server.ts, che passa alla simulazione solo le azioni che il back non ha ancora. Un'azione non è mai
// vera e simulata insieme (test/front-senza-logica.test.ts).

export { simulata, eseguiSimulata, catalogoSimulato } from './catalogo.ts'

// le simulazioni del modulo (si registrano da sole)
import './pezzi.ts'
import './accoppiamento.ts'
