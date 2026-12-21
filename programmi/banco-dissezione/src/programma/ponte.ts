// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.banco, con sei porte. Niente Node,
// niente disco, niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('banco', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('banco:azione', nome, dati),
  scegliModello: () => ipcRenderer.invoke('banco:scegli-modello'),
  riapri: (codice: string) => ipcRenderer.invoke('banco:riapri', codice),
  scegliAnalisi: (codice: string) => ipcRenderer.invoke('banco:scegli-analisi', codice),
  scheletroFoto: (codice: string, base?: number) => ipcRenderer.invoke('banco:scheletro-foto', codice, base ?? null),
  pelleVestito: (codice: string, avvia: boolean) => ipcRenderer.invoke('banco:pelle-vestito', codice, avvia),
})
