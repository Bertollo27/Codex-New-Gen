// I motori iscritti al banco, in ordine di giro. Ogni motore nuovo del capannone si aggiunge qui.
import type { MotoreBanco } from '../motore.ts'
import { motoreCrescita } from './crescita.ts'
import { motoreGiornale } from './giornale.ts'
import { motoreMercato } from './mercato.ts'
import { motoreMestieri } from './mestieri.ts'
import { motorePaese } from './paese.ts'
import { motorePolitica } from './politica.ts'
import { motoreRelazioni } from './relazioni.ts'
import { motoreVuoto } from './vuoto.ts'

export const MOTORI: Record<string, () => MotoreBanco> = {
  vuoto: motoreVuoto,
  paese: motorePaese,
  giornale: motoreGiornale,
  relazioni: motoreRelazioni,
  crescita: motoreCrescita,
  mercato: motoreMercato,
  mestieri: motoreMestieri,
  politica: motorePolitica,
}
