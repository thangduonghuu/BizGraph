import { X } from 'lucide-react'
import type { Graph } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'

interface Props {
  graph: Graph
}

export function NodeDetailPanel({ graph }: Props) {
  const { selectedNodeId, setSelectedNodeId } = useGraphUI()
  const node = graph.nodes.find((n) => n.id === selectedNodeId)
  if (!node) {
    return (
      <div className="h-full flex items-center justify-center text-center px-6">
        <p className="text-sm text-neutral-400 dark:text-neutral-500">
          Click a node in the graph — or search above — to see its details, connections, and source documents here.
        </p>
      </div>
    )
  }

  const edges = graph.edges.filter((e) => e.source === node.id || e.target === node.id)
  const nodeById = new Map(graph.nodes.map((n) => [n.id, n]))
  const community = graph.communities.find((c) => c.id === node.community_id)

  return (
    <div className="p-4 text-sm overflow-y-auto h-full">
      <div className="flex items-start justify-between gap-2">
        <h2 className="font-semibold text-lg leading-tight text-neutral-900 dark:text-neutral-100">
          {node.canonical_name}
        </h2>
        <button
          onClick={() => setSelectedNodeId(null)}
          className="text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200 shrink-0 -mt-0.5 -mr-0.5 h-6 w-6 rounded-full hover:bg-neutral-200/70 dark:hover:bg-neutral-700/70 flex items-center justify-center"
          aria-label="Close"
        >
          <X size={14} />
        </button>
      </div>
      <div className="flex items-center gap-1.5 flex-wrap mt-1.5">
        <span className="rounded-full bg-neutral-200 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 px-2 py-0.5 text-xs font-medium">
          {node.type}
        </span>
        <span className="text-xs text-neutral-400 dark:text-neutral-500">
          {node.degree} connection{node.degree === 1 ? '' : 's'}
        </span>
        {community && <span className="text-xs text-neutral-400 dark:text-neutral-500">· {community.label}</span>}
      </div>
      {node.aliases.length > 0 && (
        <div className="text-xs text-neutral-500 dark:text-neutral-400 mt-2">
          Also known as: <span className="italic">{node.aliases.join(', ')}</span>
        </div>
      )}
      {node.description && (
        <p className="mt-3 text-neutral-600 dark:text-neutral-300 leading-relaxed">{node.description}</p>
      )}

      <h3 className="font-semibold mt-5 mb-2 text-[11px] uppercase tracking-wide text-neutral-400 dark:text-neutral-500">
        Connections ({edges.length})
      </h3>
      <ul className="flex flex-col gap-0.5 -mx-2">
        {edges.map((e) => {
          const isSource = e.source === node.id
          const other = nodeById.get(isSource ? e.target : e.source)
          return (
            <li key={e.id}>
              <button
                onClick={() => other && setSelectedNodeId(other.id)}
                className="text-left w-full hover:bg-neutral-100 dark:hover:bg-neutral-800 rounded-lg px-2 py-1.5 flex items-baseline justify-between gap-2"
              >
                <span>
                  <span className="text-neutral-400 dark:text-neutral-500">
                    {isSource ? e.relation.replace(/_/g, ' ') : `${e.relation.replace(/_/g, ' ')} ←`}
                  </span>{' '}
                  <span className="font-medium text-neutral-800 dark:text-neutral-100">{other?.canonical_name}</span>
                </span>
                <span
                  className={`shrink-0 text-[10px] font-semibold uppercase tracking-wide ${
                    e.confidence === 'EXTRACTED'
                      ? 'text-emerald-600 dark:text-emerald-400'
                      : 'text-amber-600 dark:text-amber-400'
                  }`}
                >
                  {e.confidence === 'EXTRACTED' ? 'Extracted' : 'Inferred'}
                </span>
              </button>
            </li>
          )
        })}
      </ul>

      <h3 className="font-semibold mt-5 mb-2 text-[11px] uppercase tracking-wide text-neutral-400 dark:text-neutral-500">
        Source documents
      </h3>
      <ul className="flex flex-col gap-1 text-xs text-neutral-500 dark:text-neutral-400">
        {node.mentions.map((m, i) => (
          <li key={i} className="flex items-baseline gap-1.5">
            <span className="text-neutral-300 dark:text-neutral-600">·</span>
            <span>
              "{m.raw_name}" <span className="text-neutral-400 dark:text-neutral-500">— {m.chunk_id}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
