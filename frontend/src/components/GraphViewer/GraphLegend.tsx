import type { Community } from '../../api/types'

interface Props {
  communities: Community[]
}

/** Static reading key for the two encodings that live outside the
 * click-to-filter community chips: node size (degree) and edge line
 * style (confidence). Community color itself is legended by the filter
 * chips below (toggle-to-isolate doubles as the legend). */
export function GraphLegend({ communities }: Props) {
  if (communities.length === 0) return null
  return (
    <div className="shrink-0 flex flex-col gap-1.5 text-xs text-neutral-500 dark:text-neutral-400 pt-0.5">
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center gap-1">
          <svg width="22" height="14" viewBox="0 0 22 14" aria-hidden>
            <line x1="1" y1="7" x2="21" y2="7" stroke="currentColor" strokeWidth="2" />
          </svg>
          Extracted
        </span>
        <span className="inline-flex items-center gap-1">
          <svg width="22" height="14" viewBox="0 0 22 14" aria-hidden>
            <line x1="1" y1="7" x2="21" y2="7" stroke="currentColor" strokeWidth="2" strokeDasharray="3,3" />
          </svg>
          Inferred
        </span>
      </div>
      <div className="flex items-center gap-1.5">
        <svg width="26" height="16" viewBox="0 0 26 16" aria-hidden>
          <circle cx="7" cy="8" r="3" fill="currentColor" />
          <circle cx="19" cy="8" r="6" fill="currentColor" />
        </svg>
        Node size = connections
      </div>
    </div>
  )
}
