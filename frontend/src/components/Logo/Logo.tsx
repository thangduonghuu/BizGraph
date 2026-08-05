interface LogoMarkProps {
  className?: string
}

/** The bare glyph — a hub node connected to three satellites, echoing the
 * app's own graph view (this is literally what `explain <entity>` draws:
 * one node and its immediate connections). Uses currentColor so it can be
 * dropped on any background via a text-color className. */
export function LogoMark({ className }: LogoMarkProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <g stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
        <line x1="12" y1="15" x2="12" y2="5.5" />
        <line x1="12" y1="15" x2="5.5" y2="11" />
        <line x1="12" y1="15" x2="18.5" y2="11" />
      </g>
      <circle cx="12" cy="5" r="2" fill="currentColor" />
      <circle cx="5" cy="11" r="2" fill="currentColor" />
      <circle cx="19" cy="11" r="2" fill="currentColor" />
      <circle cx="12" cy="15" r="3" fill="currentColor" />
    </svg>
  )
}

interface LogoBadgeProps {
  size?: number
  className?: string
}

/** The glyph on a rounded accent-colored badge — the app's brand mark, used
 * in the sidebar header (both expanded and collapsed states). */
export function LogoBadge({ size = 24, className = '' }: LogoBadgeProps) {
  return (
    <div
      className={`rounded-md bg-accent-600 flex items-center justify-center text-white shrink-0 ${className}`}
      style={{ height: size, width: size }}
    >
      <LogoMark className="h-[62%] w-[62%]" />
    </div>
  )
}
