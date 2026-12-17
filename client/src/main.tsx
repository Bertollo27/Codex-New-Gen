import { createRoot } from 'react-dom/client'
import { App } from './App.tsx'
import './stile.css'
import { accendiTema, temaSalvato, accendiBagliore } from './kit/indice.ts'

accendiTema(temaSalvato())
accendiBagliore()

createRoot(document.getElementById('radice')!).render(<App />)
