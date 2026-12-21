// PONTE della striscia delle schede (base comune): vede solo le schede, niente altro.
import { contextBridge, ipcRenderer } from 'electron'
import { esponiStriscia } from '../../../comune/src/schede-ponte.ts'

esponiStriscia(contextBridge, ipcRenderer)
