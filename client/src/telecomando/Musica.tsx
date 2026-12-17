// La schermata MUSICA della pulsantiera del telecomando (Nico 17/12/2026, specs/013-suono-telecomando; demo «Il suono
// in NG», luogo 13). Cosa suona adesso e da dove viene (programma o Mano), umore e tensione a passi, la durata del
// ritocco e ↺ torna al programma, il momento clou pronto (pulsa), il silenzio di scena, i tre strati, e la porta verso
// la pagina Suono. Solo disegno e azioni: i conti li fa suono.adesso.* (simulazione, poi direttore e regia nel back).

import { azione } from '../server.ts'
import type { SceltaMomento, StratoAdesso, SuonoAdesso } from '../../../moduli/suono/forme/adesso.ts'

const STRATI: [StratoAdesso, string][] = [['orchestra', 'Orchestra'], ['effetti', 'Effetti'], ['momenti', 'Momenti']]
const PASSO = 10

export function Musica({ adesso, cambia, ambiente, apriSuono, avvisa }: {
  adesso: SuonoAdesso | null; cambia: (s: SuonoAdesso) => void; ambiente: string | undefined
  apriSuono: () => void; avvisa: (t: string) => void
}) {
  const fai = (nome: string, dati?: unknown, detto?: string) => azione<SuonoAdesso>(nome, dati).then((s) => { cambia(s); if (detto) avvisa(detto) }, (e: Error) => avvisa(e.message))
  if (!adesso) return <p className="ng-tenue">Leggo cosa suona…</p>
  const { suona, clima, origine, mano, silenzio, momento, strati } = adesso
  const prova = ambiente === 'officina'
  const passo = (k: 'umore' | 'tensione', verso: number) => fai('suono.adesso.clima', { [k]: clima[k] + verso * PASSO })
  const sceltaMomento = (scelta: SceltaMomento, detto: string) => fai('suono.adesso.momento', { scelta }, detto)

  return <div className="ng-musica">
    <div className={`ng-lcd ng-suona ${suona.strato}`} title="Cosa si sente adesso">
      <span>{suona.strato === 'momento' ? '♪ ' : ''}{suona.nome}</span>
      <small>{suona.strato === 'silenzio' ? 'tutto tace' : suona.strato === 'momento' ? 'momento clou' : 'orchestra dal vivo'}{prova ? ' · prova' : ''}</small>
    </div>

    <div className={`ng-origine ${origine}`}>
      {origine === 'mano' ? <>✋ Mano · {mano?.durata === 'solo-ora' ? 'solo ora' : 'fino a fine scena'}</> : 'Dal programma (automatico)'}
    </div>

    {(['umore', 'tensione'] as const).map((k) => <div key={k} className="ng-passo" role="group" aria-label={k === 'umore' ? 'Umore' : 'Tensione'}>
      <span>{k === 'umore' ? 'Umore' : 'Tensione'}</span>
      <button type="button" aria-label={`Meno ${k}`} onClick={() => passo(k, -1)}>−</button>
      <output>{k === 'umore' && clima[k] > 0 ? '+' : ''}{clima[k]}</output>
      <button type="button" aria-label={`Più ${k}`} onClick={() => passo(k, 1)}>+</button>
    </div>)}

    {origine === 'mano' && <div className="ng-mano-durata" role="group" aria-label="Quanto dura il ritocco">
      <button type="button" aria-pressed={mano?.durata === 'solo-ora'} onClick={() => fai('suono.adesso.mano', { durata: 'solo-ora' })}>Solo ora</button>
      <button type="button" aria-pressed={mano?.durata === 'fine-scena'} onClick={() => fai('suono.adesso.mano', { durata: 'fine-scena' })}>Fine scena</button>
      <button type="button" title="Il ritocco diventa il programma di questa scena" onClick={() => fai('suono.adesso.mano', { durata: 'tienilo' }, 'Tenuto: ora è il programma')}>Tienilo</button>
      <button type="button" className="ng-ritorna" onClick={() => fai('suono.adesso.ritorna', undefined, '↺ Torna al programma, sfumando')}>↺ Programma</button>
    </div>}

    {momento && <div className={`ng-momento ${momento.stato}`}>
      <b>{momento.stato === 'pronto' ? 'Momento pronto' : 'Suona il momento'}: {momento.nome}</b>
      {momento.stato === 'pronto'
        ? <div className="ng-riga">
            <button type="button" className="primo" onClick={() => sceltaMomento('fine-frase', 'Entra a fine frase')}>A fine frase</button>
            <button type="button" onClick={() => sceltaMomento('subito', 'Entra subito')}>Subito</button>
            <button type="button" onClick={() => sceltaMomento('non-ora', 'Rimandato')}>Non ora</button>
          </div>
        : <div className="ng-riga"><button type="button" onClick={() => sceltaMomento('rientra', 'Rientro: ponte verso l\'orchestra')}>Rientra</button></div>}
    </div>}

    <div className="ng-strati" role="group" aria-label="Strati">
      {STRATI.map(([k, n]) => <label key={k}><span>{n}</span>
        <input type="range" min={0} max={100} step={5} value={strati[k]} aria-label={n} onChange={(e) => fai('suono.adesso.strato', { strato: k, livello: Number(e.target.value) })} /></label>)}
    </div>

    <div className="ng-riga">
      <button type="button" className={`ng-silenzio${silenzio ? ' acceso' : ''}`} aria-pressed={silenzio}
        onClick={() => fai('suono.adesso.silenzio', { acceso: !silenzio }, silenzio ? 'Torna il suono' : 'Silenzio di scena')}>{silenzio ? 'Riaccendi' : 'Silenzio di scena'}</button>
      <button type="button" onClick={apriSuono} title="La pagina Suono dell'Officina">Apri Suono ›</button>
    </div>
  </div>
}
