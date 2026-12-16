// L'elenco dei LIVELLI di un editor (kit comune, react-arborist): albero con trascinamento, rinomina col doppio clic,
// selezione multipla e righe virtuali (si disegnano solo quelle visibili, anche con migliaia di voci). La pagina dà le
// voci e riceve le scelte; spostare o rinominare diventa un'azione per il server.

import { Tree, type NodeRendererProps } from 'react-arborist'

export interface VoceLivello { id: string; nome: string; figli?: VoceLivello[] }

function Riga({ node, style, dragHandle }: NodeRendererProps<VoceLivello>) {
  return (
    <div style={style} ref={dragHandle} className={`ng-livello${node.isSelected ? ' scelto' : ''}`} onClick={() => node.isInternal && node.toggle()}>
      {node.isInternal ? (node.isOpen ? '▾ ' : '▸ ') : '· '}
      {node.isEditing
        ? <input autoFocus defaultValue={node.data.nome} onBlur={() => node.reset()} onKeyDown={(e) => { if (e.key === 'Enter') node.submit(e.currentTarget.value); if (e.key === 'Escape') node.reset() }} />
        : node.data.nome}
    </div>
  )
}

export default function Livelli({ voci, scegli, sposta, rinomina, altezza = 300, larghezza = 280 }: {
  voci: VoceLivello[]; scegli?: (ids: string[]) => void
  sposta?: (ids: string[], dentro: string | null, posto: number) => void; rinomina?: (id: string, nome: string) => void
  altezza?: number; larghezza?: number
}) {
  return (
    <Tree<VoceLivello> data={voci} childrenAccessor="figli" idAccessor="id" height={altezza} width={larghezza} rowHeight={28} indent={16}
      onSelect={(n) => scegli?.(n.map((x) => x.id))}
      onMove={({ dragIds, parentId, index }) => sposta?.(dragIds, parentId, index)}
      onRename={({ id, name }) => rinomina?.(id, name)}
      disableDrag={!sposta} disableEdit={!rinomina}>
      {Riga}
    </Tree>
  )
}
