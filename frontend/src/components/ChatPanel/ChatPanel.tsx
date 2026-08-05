import { Loader2, Send } from 'lucide-react'
import { useState } from 'react'
import { streamQuery } from '../../api/client'
import { useGraph, useSuggestedQuestions } from '../../api/hooks'
import type { ChatMessage } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'
import { MessageList } from './MessageList'
import { StarterQuestions } from './StarterQuestions'

interface Props {
  projectId: string
}

export function ChatPanel({ projectId }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const graphQuery = useGraph(projectId)
  const suggestedQuestions = useSuggestedQuestions(projectId)
  const { setHighlighted } = useGraphUI()

  const graphNodes = graphQuery.data?.nodes ?? []

  async function send(question: string) {
    if (!question.trim() || isStreaming) return
    setInput('')
    setIsStreaming(true)
    setMessages((prev) => [...prev, { role: 'user', content: question }, { role: 'assistant', content: '' }])

    const history = messages.map((m) => ({ role: m.role, content: m.content }))
    try {
      for await (const event of streamQuery(projectId, question, history)) {
        if (event.type === 'token') {
          setMessages((prev) => {
            const next = [...prev]
            next[next.length - 1] = { ...next[next.length - 1], content: next[next.length - 1].content + event.content }
            return next
          })
        } else {
          setMessages((prev) => {
            const next = [...prev]
            next[next.length - 1] = {
              ...next[next.length - 1],
              citations: event.citations,
              subgraph: event.subgraph,
              truncated: event.truncated,
            }
            return next
          })
          setHighlighted(event.subgraph)
        }
      }
    } catch (err) {
      setMessages((prev) => {
        const next = [...prev]
        next[next.length - 1] = { ...next[next.length - 1], content: `Error: ${(err as Error).message}` }
        return next
      })
    } finally {
      setIsStreaming(false)
    }
  }

  return (
    <div className="flex flex-col h-full">
      <MessageList messages={messages} graphNodes={graphNodes} />
      {messages.length === 0 && (
        <StarterQuestions
          questions={suggestedQuestions.data ?? []}
          onPick={send}
          disabled={isStreaming}
        />
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          send(input)
        }}
        className="border-t border-neutral-200 dark:border-neutral-800 bg-neutral-50/60 dark:bg-neutral-800/40 p-3 flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your business..."
          disabled={isStreaming}
          className="flex-1 rounded-full border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800 px-4 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 focus:border-accent-400 disabled:opacity-50 placeholder:text-neutral-400"
        />
        <button
          type="submit"
          disabled={isStreaming || !input.trim()}
          aria-label="Send"
          className="rounded-full bg-accent-600 hover:bg-accent-700 text-white h-9 w-9 shrink-0 flex items-center justify-center disabled:opacity-40 disabled:hover:bg-accent-600 transition-colors"
        >
          {isStreaming ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
        </button>
      </form>
    </div>
  )
}
