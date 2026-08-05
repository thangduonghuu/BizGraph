import { MessageCircle } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ChatMessage, GraphNode } from '../../api/types'
import { MessageBubble } from './MessageBubble'

interface Props {
  messages: ChatMessage[]
  graphNodes: GraphNode[]
}

export function MessageList({ messages, graphNodes }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="flex-1 overflow-y-auto px-4 py-4 flex flex-col gap-4">
      {messages.length === 0 && (
        <div className="flex-1 flex items-center justify-center text-center px-4">
          <div>
            <MessageCircle size={28} className="mx-auto mb-2 text-neutral-300 dark:text-neutral-600" strokeWidth={1.5} />
            <p className="text-sm text-neutral-500 dark:text-neutral-400">
              Ask a question about your business documents.
            </p>
            <p className="text-xs text-neutral-400 dark:text-neutral-500 mt-1">
              Answers are grounded in your knowledge graph, with citations back to the source.
            </p>
          </div>
        </div>
      )}
      {messages.map((m, i) => (
        <MessageBubble key={i} message={m} graphNodes={graphNodes} />
      ))}
      <div ref={bottomRef} />
    </div>
  )
}
