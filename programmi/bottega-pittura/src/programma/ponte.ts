// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.bottega, con quattro porte. Niente
// Node, niente disco, niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('bottega', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('bottega:azione', nome, dati),
  scegliPacchetto: () => ipcRenderer.invoke('bottega:scegli-pacchetto'),
  esempio: (codice: string, n: number) => ipcRenderer.invoke('bottega:esempio', codice, n),
  apriInArrivo: () => ipcRenderer.invoke('bottega:apri-in-arrivo'),
})
