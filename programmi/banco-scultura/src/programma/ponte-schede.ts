// PONTE della striscia delle schede: vede solo le schede (aprire, chiudere, rinominare, spostare), niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('schede', {
  attiva: (t: string) => ipcRenderer.invoke('schede:attiva', t),
  chiudi: (t: string) => ipcRenderer.invoke('schede:chiudi', t),
  nuova: () => ipcRenderer.invoke('schede:nuova'),
  rinomina: (t: string, nome: string) => ipcRenderer.invoke('schede:rinomina', t, nome),
  sposta: (t: string, verso: number) => ipcRenderer.invoke('schede:sposta', t, verso),
  suStato: (f: (x: unknown) => void) => { ipcRenderer.on('schede:stato', (_e, x) => f(x)) },
})
