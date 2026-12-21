// PONTE della striscia delle schede (preload): vede solo le schede (aprire, chiudere, rinominare, spostare), niente
// altro. Ogni programma ha un suo ponte di una riga che chiama questa funzione con contextBridge e ipcRenderer di
// Electron (la base comune non importa Electron).
/* eslint-disable @typescript-eslint/no-explicit-any */
export function esponiStriscia (contextBridge: { exposeInMainWorld (n: string, v: unknown): void }, ipcRenderer: { invoke (c: string, ...a: unknown[]): Promise<any>; on (c: string, f: (e: unknown, x: any) => void): unknown }) {
  contextBridge.exposeInMainWorld('schede', {
    attiva: (t: string) => ipcRenderer.invoke('schede:attiva', t),
    chiudi: (t: string) => ipcRenderer.invoke('schede:chiudi', t),
    nuova: () => ipcRenderer.invoke('schede:nuova'),
    rinomina: (t: string, nome: string) => ipcRenderer.invoke('schede:rinomina', t, nome),
    sposta: (t: string, verso: number) => ipcRenderer.invoke('schede:sposta', t, verso),
    stato: () => ipcRenderer.invoke('schede:stato'),
    suStato: (f: (x: unknown) => void) => { ipcRenderer.on('schede:stato', (_e, x) => f(x)) },
  })
}
