// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.scultura, con tre porte. Niente
// Node, niente disco, niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('scultura', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('scultura:azione', nome, dati),
  scegliRicetta: () => ipcRenderer.invoke('scultura:scegli-ricetta'),
  esempio: () => ipcRenderer.invoke('scultura:esempio'),
})
