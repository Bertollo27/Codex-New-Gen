import { createRoot } from 'react-dom/client'
import { App } from './App.tsx'
import './stile.css'
import { accendiTema, temaSalvato } from './kit/indice.ts'

accendiTema(temaSalvato())

createRoot(document.getElementById('radice')!).render(<App />)
