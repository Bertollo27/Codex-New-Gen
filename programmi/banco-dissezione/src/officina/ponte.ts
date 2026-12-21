// PONTE DELL'OFFICINA (preload della finestra nascosta): riceve un lavoro dal programma e gli rimanda l'esito.
// Nessun altro accesso: niente Node, niente disco.
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('officina', {
  suLavoro: (f: (tipo: string, dati: unknown) => Promise<unknown>) => {
    ipcRenderer.on('officina:lavoro', async (_e, id: number, tipo: string, dati: unknown) => {
      try { ipcRenderer.send('officina:esito', id, { ok: true, valore: await f(tipo, dati) }) } catch (e) { ipcRenderer.send('officina:esito', id, { ok: false, messaggio: (e as Error)?.message ?? String(e) }) }
    })
    ipcRenderer.send('officina:pronta')
  },
})
