import type { SuggestedQuestion } from '../../api/types'

interface Props {
  questions: SuggestedQuestion[]
  onPick: (question: string) => void
  disabled?: boolean
}

export function StarterQuestions({ questions, onPick, disabled }: Props) {
  if (questions.length === 0) return null
  return (
    <div className="px-4 pb-3 flex flex-col gap-1.5 items-center">
      <div className="text-[11px] uppercase tracking-wide text-neutral-400 dark:text-neutral-500 mb-0.5">
        Try asking
      </div>
      <div className="flex flex-wrap gap-2 justify-center">
        {questions.map((q, i) => (
          <button
            key={i}
            disabled={disabled}
            onClick={() => onPick(q.question)}
            className="text-xs rounded-full border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-800/60 px-3 py-1.5 text-neutral-600 dark:text-neutral-300 hover:border-accent-300 hover:text-accent-700 dark:hover:border-accent-500 dark:hover:text-accent-300 disabled:opacity-50 transition-colors"
          >
            {q.question}
          </button>
        ))}
      </div>
    </div>
  )
}
