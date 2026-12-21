// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.movimenti. Niente Node, niente disco.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('movimenti', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('movimenti:azione', nome, dati),
  scegliFile: (tavolo: string) => ipcRenderer.invoke('movimenti:scegli-file', tavolo),
  nuovaScheda: () => ipcRenderer.invoke('movimenti:nuova-scheda'),
  foto: (richiesta: string, png: string) => ipcRenderer.send('movimenti:foto', richiesta, png),
  suEvento: (f: (x: unknown) => void) => { ipcRenderer.on('movimenti:evento', (_e, x) => f(x)) },
})
