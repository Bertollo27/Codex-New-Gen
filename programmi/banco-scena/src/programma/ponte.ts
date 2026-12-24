// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.scena. Niente Node, niente disco.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('scena', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('scena:azione', nome, dati),
  suNotizia: (f: (x: unknown) => void) => { ipcRenderer.on('scena:notizia', (_e, x) => f(x)) },
})
