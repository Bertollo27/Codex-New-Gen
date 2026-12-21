// PONTE fra pagina e programma (preload di Electron): la pagina vede solo window.banco, con quattordici porte. Niente Node,
// niente disco, niente altro.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('banco', {
  azione: (nome: string, dati?: unknown) => ipcRenderer.invoke('banco:azione', nome, dati),
  scegliModello: () => ipcRenderer.invoke('banco:scegli-modello'),
  riapri: (codice: string) => ipcRenderer.invoke('banco:riapri', codice),
  apriInScheda: (codice: string) => ipcRenderer.invoke('banco:apri-in-scheda', codice),
  schedaModello: (codice: string, nome: string) => ipcRenderer.invoke('banco:scheda-modello', codice, nome),
  scegliAnalisi: (codice: string) => ipcRenderer.invoke('banco:scegli-analisi', codice),
  scheletroFoto: (codice: string, base?: number) => ipcRenderer.invoke('banco:scheletro-foto', codice, base ?? null),
  pelleVestito: (codice: string, avvia: boolean) => ipcRenderer.invoke('banco:pelle-vestito', codice, avvia),
  portaBambola: () => ipcRenderer.invoke('banco:porta-bambola'),
  completa: (codice: string, campione: string) => ipcRenderer.invoke('banco:completa', codice, campione),
  esitoCompleta: (codice: string, lavoro: string) => ipcRenderer.invoke('banco:completa-esito', codice, lavoro),
  scansione: (codice: string, nfacce: number, avvia: boolean) => ipcRenderer.invoke('banco:scansione', codice, nfacce, avvia),
  gruppo: (codice: string, nome: string, gruppo: string, nfacce: number) => ipcRenderer.invoke('banco:gruppo', codice, nome, gruppo, nfacce),
  esitoGruppo: (codice: string, lavoro: string) => ipcRenderer.invoke('banco:gruppo-esito', codice, lavoro),
})
