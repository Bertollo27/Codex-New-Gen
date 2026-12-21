// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.scultura, con le sue porte. Niente
// Node, niente disco, niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('scultura', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('scultura:azione', nome, dati),
  scegliRicetta: () => ipcRenderer.invoke('scultura:scegli-ricetta'),
  esempio: () => ipcRenderer.invoke('scultura:esempio'),
  importa: (tavolo: string) => ipcRenderer.invoke('scultura:importa', tavolo),
  cartellaStudio: () => ipcRenderer.invoke('scultura:cartella-studio'),
  nuovaFinestra: () => ipcRenderer.invoke('scultura:finestra'),
  apriTavolo: (t: string) => ipcRenderer.invoke('scultura:apri-tavolo', t),
  suEvento: (f: (x: unknown) => void) => { ipcRenderer.on('scultura:evento', (_e, x) => f(x)) },
})
