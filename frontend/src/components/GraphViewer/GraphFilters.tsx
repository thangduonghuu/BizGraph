import type { ReactNode } from 'react'
import type { Community, GraphNode } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'

interface Props {
  nodes: GraphNode[]
  communities: Community[]
  communityColors: Map<number, string>
}

function toggle<T>(set: Set<T>, value: T): Set<T> {
  const next = new Set(set)
  if (next.has(value)) next.delete(value)
  else next.add(value)
  return next
}

const CHIP_BASE = 'rounded-full border px-2.5 py-1 transition-colors'
const CHIP_ACTIVE = 'border-purple-400 bg-purple-100 text-purple-900 dark:bg-purple-900/50 dark:text-purple-100 dark:border-purple-500'
const CHIP_INACTIVE =
  'border-neutral-200 dark:border-neutral-700 text-neutral-400 dark:text-neutral-500 hover:border-neutral-300 dark:hover:border-neutral-600'

function FilterRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-baseline gap-2.5">
      <div className="w-20 shrink-0 text-[11px] font-semibold uppercase tracking-wide text-neutral-400 dark:text-neutral-500">
        {label}
      </div>
      <div className="flex flex-wrap gap-1.5">{children}</div>
    </div>
  )
}

export function GraphFilters({ nodes, communities, communityColors }: Props) {
  const { filters, setFilters } = useGraphUI()
  const types = [...new Set(nodes.map((n) => n.type))].sort()

  return (
    <div className="flex flex-col gap-2 text-xs">
      <FilterRow label="Type">
        {types.map((t) => {
          const active = filters.types.size === 0 || filters.types.has(t)
          return (
            <button
              key={t}
              onClick={() => setFilters({ ...filters, types: toggle(filters.types, t) })}
              className={`${CHIP_BASE} ${active ? CHIP_ACTIVE : CHIP_INACTIVE}`}
            >
              {t}
            </button>
          )
        })}
      </FilterRow>

      <FilterRow label="Community">
        {communities.map((c) => {
          const active = filters.communityIds.size === 0 || filters.communityIds.has(c.id)
          return (
            <button
              key={c.id}
              title={c.summary}
              onClick={() => setFilters({ ...filters, communityIds: toggle(filters.communityIds, c.id) })}
              className={`${CHIP_BASE} flex items-center gap-1.5 ${
                active
                  ? 'border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-800 text-neutral-700 dark:text-neutral-200'
                  : CHIP_INACTIVE
              }`}
            >
              <span
                className="inline-block h-2.5 w-2.5 rounded-full shrink-0"
                style={{ background: communityColors.get(c.id) ?? '#898781', opacity: active ? 1 : 0.4 }}
              />
              {c.label}
            </button>
          )
        })}
      </FilterRow>

      <FilterRow label="Confidence">
        {(['EXTRACTED', 'INFERRED'] as const).map((conf) => {
          const active = filters.confidences.size === 0 || filters.confidences.has(conf)
          return (
            <button
              key={conf}
              onClick={() => setFilters({ ...filters, confidences: toggle(filters.confidences, conf) })}
              className={`${CHIP_BASE} ${active ? CHIP_ACTIVE : CHIP_INACTIVE}`}
            >
              {conf === 'EXTRACTED' ? 'Extracted' : 'Inferred'}
            </button>
          )
        })}
      </FilterRow>
    </div>
  )
}
