import { RefreshCw, Trash2, UploadCloud, Wrench } from 'lucide-react'
import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { useDeleteDocument, useDocuments, useJob, useUploadDocument } from '../../api/hooks'
import type { DocumentRecord } from '../../api/types'

const STATUS_BADGE: Record<DocumentRecord['status'], string> = {
  uploaded: 'bg-neutral-200 text-neutral-600 dark:bg-neutral-700 dark:text-neutral-300',
  parsed: 'bg-blue-100 text-blue-700 dark:bg-blue-900/50 dark:text-blue-300',
  extracting: 'bg-amber-100 text-amber-700 dark:bg-amber-900/50 dark:text-amber-300',
  extracted: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300',
  error: 'bg-red-100 text-red-700 dark:bg-red-900/50 dark:text-red-300',
}

interface Props {
  projectId: string
}

export function UploadPanel({ projectId }: Props) {
  const documentsQuery = useDocuments(projectId)
  const upload = useUploadDocument(projectId)
  const del = useDeleteDocument(projectId)
  const { job, running: jobRunning, justFinished, rebuild, update } = useJob(projectId)
  const [uploadErrors, setUploadErrors] = useState<string[]>([])

  const onDrop = useCallback(
    async (files: File[]) => {
      setUploadErrors([])
      for (const file of files) {
        try {
          await upload.mutateAsync(file)
        } catch (err) {
          setUploadErrors((prev) => [...prev, `${file.name}: ${(err as Error).message}`])
        }
      }
    },
    [upload],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/csv': ['.csv'],
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
    },
  })

  const documents = documentsQuery.data ?? []
  const staleCount = documents.filter((d) => d.is_stale).length
  // Fully processed docs (extracted, not stale) drop off the table — they're
  // already in the graph and don't need attention. Still processing / error
  // / stale-again docs stay visible since those need the user to act.
  const visibleDocuments = documents.filter((d) => !(d.status === 'extracted' && !d.is_stale))

  return (
    <div className="p-6 max-w-3xl mx-auto flex flex-col gap-5">
      <div>
        <h1 className="text-lg font-semibold">Documents</h1>
        <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">
          Upload business documents, then build or update the knowledge graph.
        </p>
      </div>

      <div
        {...getRootProps()}
        className={`rounded-2xl border-2 border-dashed p-10 text-center cursor-pointer transition-colors ${
          isDragActive
            ? 'border-accent-400 bg-accent-50 dark:bg-accent-950/30'
            : 'border-neutral-200 dark:border-neutral-700 hover:border-neutral-300 dark:hover:border-neutral-600 bg-neutral-50/50 dark:bg-neutral-800/30'
        }`}
      >
        <input {...getInputProps()} />
        <UploadCloud size={28} className="mx-auto mb-2 text-neutral-400 dark:text-neutral-500" strokeWidth={1.5} />
        <p className="text-sm font-medium text-neutral-700 dark:text-neutral-200">
          {isDragActive ? 'Drop to upload' : 'Drag & drop documents here, or click to select'}
        </p>
        <p className="text-xs text-neutral-400 dark:text-neutral-500 mt-1">
          PDF · PPTX · XLSX · DOCX · CSV · TXT · MD
        </p>
      </div>

      {uploadErrors.length > 0 && (
        <div className="rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-xs text-red-700 dark:text-red-300 px-3 py-2">
          {uploadErrors.map((e, i) => (
            <div key={i}>{e}</div>
          ))}
        </div>
      )}

      <div className="flex items-center gap-2.5 flex-wrap">
        <button
          onClick={() => rebuild.mutate()}
          disabled={jobRunning || documents.length === 0}
          className="rounded-lg bg-accent-600 hover:bg-accent-700 text-white text-sm font-medium px-3.5 py-2 disabled:opacity-40 transition-colors inline-flex items-center gap-1.5"
        >
          <Wrench size={14} /> Rebuild graph
        </button>
        <button
          onClick={() => update.mutate()}
          disabled={jobRunning || documents.length === 0}
          className="rounded-lg border border-neutral-300 dark:border-neutral-600 text-sm font-medium px-3.5 py-2 hover:bg-neutral-50 dark:hover:bg-neutral-800 disabled:opacity-40 transition-colors inline-flex items-center gap-1.5"
        >
          <RefreshCw size={14} /> Update changed only {staleCount > 0 && `(${staleCount})`}
        </button>
        {job && (jobRunning || justFinished) && (
          <span className="text-xs text-neutral-500 dark:text-neutral-400 flex items-center gap-1.5">
            {jobRunning && <span className="h-1.5 w-1.5 rounded-full bg-amber-500 animate-pulse" />}
            {jobRunning
              ? `Processing ${job.progress.docs_done}/${job.progress.total_docs}${
                  job.progress.current_filename ? ` — ${job.progress.current_filename}` : ''
                }…`
              : job.status === 'done'
                ? 'Done — model unloaded.'
                : `Error: ${job.progress.errors.join(', ')}`}
          </span>
        )}
      </div>

      <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-neutral-400 dark:text-neutral-500 bg-neutral-50 dark:bg-neutral-800/50 border-b border-neutral-200 dark:border-neutral-800">
              <th className="py-2 px-3 font-medium">Filename</th>
              <th className="py-2 px-3 font-medium">Type</th>
              <th className="py-2 px-3 font-medium">Status</th>
              <th className="py-2 px-3 font-medium">Chunks</th>
              <th className="py-2 px-3 font-medium"></th>
            </tr>
          </thead>
          <tbody>
            {visibleDocuments.map((d) => (
              <tr key={d.doc_id} className="border-b border-neutral-100 dark:border-neutral-800/70 last:border-0 hover:bg-neutral-50/60 dark:hover:bg-neutral-800/30">
                <td className="py-2 px-3 font-medium text-neutral-800 dark:text-neutral-100">{d.filename}</td>
                <td className="py-2 px-3 text-neutral-400 dark:text-neutral-500 uppercase text-xs">{d.doc_type}</td>
                <td className="py-2 px-3">
                  <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[d.status]}`}>
                    {d.status}
                  </span>
                  {d.is_stale && d.status !== 'error' && (
                    <span className="ml-1.5 text-xs text-amber-600 dark:text-amber-400">stale</span>
                  )}
                </td>
                <td className="py-2 px-3 text-neutral-500 dark:text-neutral-400">{d.chunk_count}</td>
                <td className="py-2 px-3 text-right">
                  <button
                    onClick={() => del.mutate(d.doc_id)}
                    aria-label="Delete document"
                    className="text-neutral-400 hover:text-red-600 dark:hover:text-red-400 inline-flex items-center"
                  >
                    <Trash2 size={14} />
                  </button>
                </td>
              </tr>
            ))}
            {visibleDocuments.length === 0 && (
              <tr>
                <td colSpan={5} className="py-8 text-center text-neutral-400 dark:text-neutral-500 text-sm">
                  {documents.length === 0 ? 'No documents ingested yet.' : 'All documents processed.'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
