// La TAVOLOZZA DEI COMANDI (kit comune, cmdk): Ctrl+K apre una casella dove si scrive cosa si vuole fare e si va,
// senza cercare nei menu. Ogni editor può aggiungere i suoi comandi. Si carica solo alla prima pressione di Ctrl+K.

import { Command } from 'cmdk'

export interface VoceComando { gruppo: string; nome: string; fai: () => void }

export default function Comandi({ voci, chiudi }: { voci: VoceComando[]; chiudi: () => void }) {
  const gruppi = [...new Set(voci.map((v) => v.gruppo))]
  return (
    <div className="ng-comandi" onPointerDown={(e) => { if (e.target === e.currentTarget) chiudi() }}>
      <Command label="Comandi" loop onKeyDown={(e) => { if (e.key === 'Escape') chiudi() }}>
        <Command.Input autoFocus placeholder="Dove vuoi andare o cosa vuoi fare?" />
        <Command.List>
          <Command.Empty>Nessun comando con queste parole.</Command.Empty>
          {gruppi.map((g) => <Command.Group key={g} heading={g}>
            {voci.filter((v) => v.gruppo === g).map((v) => <Command.Item key={v.nome} value={v.nome} onSelect={() => { chiudi(); v.fai() }}>{v.nome}</Command.Item>)}
          </Command.Group>)}
        </Command.List>
      </Command>
    </div>
  )
}
