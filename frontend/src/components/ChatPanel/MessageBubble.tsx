import type { ChatMessage, GraphNode } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'

interface Props {
  message: ChatMessage
  graphNodes: GraphNode[]
}

/** Splits assistant text on any graph node's canonical name (longest names
 * first, so "Platform Team" wins over a shorter false match) and renders
 * each match as a clickable span that selects that node in the graph view. */
function renderWithEntityLinks(text: string, nodes: GraphNode[], onPick: (id: string) => void) {
  if (nodes.length === 0) return text
  const sorted = [...nodes].sort((a, b) => b.canonical_name.length - a.canonical_name.length)
  const pattern = sorted.map((n) => n.canonical_name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')
  if (!pattern) return text
  const regex = new RegExp(`(${pattern})`, 'g')
  const parts = text.split(regex)
  const byName = new Map(nodes.map((n) => [n.canonical_name, n.id]))

  return parts.map((part, i) => {
    const nodeId = byName.get(part)
    if (nodeId) {
      return (
        <button
          key={i}
          onClick={() => onPick(nodeId)}
          className="underline decoration-purple-400/60 decoration-2 underline-offset-2 font-medium text-purple-700 dark:text-purple-300 hover:text-purple-500 dark:hover:text-purple-200"
        >
          {part}
        </button>
      )
    }
    return part
  })
}

function TypingDots() {
  return (
    <span className="inline-flex gap-1 items-center h-4">
      <span className="h-1.5 w-1.5 rounded-full bg-neutral-400 dark:bg-neutral-500 animate-bounce [animation-delay:-0.3s]" />
      <span className="h-1.5 w-1.5 rounded-full bg-neutral-400 dark:bg-neutral-500 animate-bounce [animation-delay:-0.15s]" />
      <span className="h-1.5 w-1.5 rounded-full bg-neutral-400 dark:bg-neutral-500 animate-bounce" />
    </span>
  )
}

export function MessageBubble({ message, graphNodes }: Props) {
  const { setSelectedNodeId, setHighlighted } = useGraphUI()
  const isUser = message.role === 'user'
  const isEmptyPending = !isUser && message.content === ''

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[88%] rounded-2xl px-4 py-3 text-[13.5px] leading-relaxed whitespace-pre-wrap ${
          isUser
            ? 'bg-purple-600 text-white rounded-br-md'
            : 'bg-neutral-100 dark:bg-neutral-800/80 text-neutral-800 dark:text-neutral-100 rounded-bl-md border border-neutral-200/70 dark:border-neutral-700/50'
        }`}
      >
        <div>
          {isEmptyPending ? (
            <TypingDots />
          ) : isUser ? (
            message.content
          ) : (
            renderWithEntityLinks(message.content, graphNodes, setSelectedNodeId)
          )}
        </div>
        {!isUser && message.citations && message.citations.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-neutral-300/50 dark:border-neutral-600/40 pt-2.5">
            {message.citations.map((c) => (
              <button
                key={c.index}
                title={c.snippet}
                onClick={() => {
                  const nodeIds = graphNodes
                    .filter((n) => n.mentions.some((m) => m.doc_id === c.doc_id && m.chunk_id === c.chunk_id))
                    .map((n) => n.id)
                  setHighlighted({ nodes: nodeIds, edges: [] })
                }}
                className="text-xs rounded-full bg-white dark:bg-neutral-700/70 border border-neutral-200 dark:border-neutral-600 px-2 py-0.5 hover:bg-neutral-50 dark:hover:bg-neutral-600 text-neutral-600 dark:text-neutral-300"
              >
                <span className="text-neutral-400 dark:text-neutral-500">[{c.index}]</span> {c.filename}
              </button>
            ))}
          </div>
        )}
        {!isUser && message.truncated && (
          <div className="mt-1.5 text-xs text-amber-600 dark:text-amber-400">
            Note: the graph context was truncated to fit the model's context window.
          </div>
        )}
      </div>
    </div>
  )
}
