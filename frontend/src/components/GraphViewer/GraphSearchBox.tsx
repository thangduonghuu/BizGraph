import { Search } from 'lucide-react'
import { useMemo, useState } from 'react'
import type { GraphNode } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'

interface Props {
  nodes: GraphNode[]
}

export function GraphSearchBox({ nodes }: Props) {
  const [query, setQuery] = useState('')
  const { setSelectedNodeId } = useGraphUI()

  const matches = useMemo(() => {
    if (!query.trim()) return []
    const q = query.toLowerCase()
    return nodes
      .filter((n) => n.canonical_name.toLowerCase().includes(q) || n.aliases.some((a) => a.toLowerCase().includes(q)))
      .slice(0, 8)
  }, [query, nodes])

  return (
    <div className="relative">
      <div className="relative">
        <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-neutral-400 pointer-events-none">
          <Search size={14} />
        </span>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search entities…"
          className="w-full rounded-full border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-800 pl-8 pr-3 py-1.5 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 focus:border-accent-400 placeholder:text-neutral-400"
        />
      </div>
      {matches.length > 0 && (
        <div className="absolute z-10 mt-1.5 w-full rounded-xl border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-800 shadow-lg max-h-56 overflow-y-auto py-1">
          {matches.map((n) => (
            <button
              key={n.id}
              onClick={() => {
                setSelectedNodeId(n.id)
                setQuery('')
              }}
              className="block w-full text-left px-3 py-1.5 text-sm hover:bg-neutral-50 dark:hover:bg-neutral-700/70"
            >
              {n.canonical_name} <span className="text-neutral-400 text-xs">{n.type}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
