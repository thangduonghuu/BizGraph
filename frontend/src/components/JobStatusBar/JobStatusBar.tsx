import { Loader2 } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useParams } from 'react-router-dom'
import { useJob } from '../../api/hooks'

/** Renders across every page of a project (not just the Documents tab), so
 * "the AI is working" is visible no matter where you navigate to while a
 * rebuild/update job is running, and survives a page reload since job state
 * is read from the server rather than local component state. */
export function JobStatusBar() {
  const { projectId } = useParams<{ projectId: string }>()
  if (!projectId) return null
  return <JobStatusBarForProject projectId={projectId} />
}

function JobStatusBarForProject({ projectId }: { projectId: string }) {
  const { job, running, justFinished } = useJob(projectId)
  const originalTitle = useRef(document.title)

  // Also surface progress in the tab title, since the whole point is to
  // notice this is running even when you've switched to another window
  // while Ollama chews through documents in the background.
  useEffect(() => {
    if (running && job) {
      document.title = `(${job.progress.docs_done}/${job.progress.total_docs}) ${originalTitle.current}`
    } else {
      document.title = originalTitle.current
    }
    return () => {
      document.title = originalTitle.current
    }
  }, [running, job])

  if (!job || !(running || justFinished)) return null

  if (running) {
    const { docs_done, total_docs, current_filename } = job.progress
    return (
      <div className="shrink-0 px-4 py-1.5 text-xs flex items-center gap-2 border-b bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-300">
        <Loader2 size={12} className="animate-spin shrink-0" />
        <span className="truncate">
          AI is processing document {docs_done}/{total_docs}
          {current_filename ? ` — ${current_filename}` : ''}… model stays loaded in Ollama until this
          finishes, then unloads to free memory.
        </span>
      </div>
    )
  }

  if (job.status === 'error') {
    return (
      <div className="shrink-0 px-4 py-1.5 text-xs flex items-center gap-2 border-b bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-900 text-red-700 dark:text-red-300">
        <span className="truncate">Finished with errors: {job.progress.errors.join(', ')}</span>
      </div>
    )
  }

  return (
    <div className="shrink-0 px-4 py-1.5 text-xs flex items-center gap-2 border-b bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-900 text-emerald-700 dark:text-emerald-300">
      <span>Done — {job.progress.docs_done} document{job.progress.docs_done === 1 ? '' : 's'} processed, model unloaded from memory.</span>
    </div>
  )
}
