import type { DocumentRecord, Graph, HealthStatus, JobProgress, QueryEvent, SuggestedQuestion } from './types'

const BASE = '/api'

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init)
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`${res.status} ${text}`)
  }
  return res.json() as Promise<T>
}

export function fetchHealth() {
  return json<HealthStatus>('/health')
}

export function fetchDocuments() {
  return json<DocumentRecord[]>('/documents')
}

export async function uploadDocument(file: File): Promise<DocumentRecord> {
  const form = new FormData()
  form.append('file', file)
  return json<DocumentRecord>('/documents', { method: 'POST', body: form })
}

export function deleteDocument(docId: string) {
  return json<{ deleted: string }>(`/documents/${docId}`, { method: 'DELETE' })
}

export function triggerRebuild() {
  return json<{ job_id: string }>('/rebuild', { method: 'POST' })
}

export function triggerUpdate() {
  return json<{ job_id: string }>('/update', { method: 'POST' })
}

export function fetchJobStatus(jobId: string) {
  return json<JobProgress>(`/jobs/${jobId}`)
}

export function fetchGraph() {
  return json<Graph>('/graph')
}

export function fetchSuggestedQuestions() {
  return json<SuggestedQuestion[]>('/suggested-questions')
}

/** Parses a text/event-stream response body into individual JSON events. */
async function* streamSse(response: Response): AsyncGenerator<QueryEvent> {
  if (!response.body) return
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const line = part.split('\n').find((l) => l.startsWith('data: '))
      if (!line) continue
      yield JSON.parse(line.slice('data: '.length)) as QueryEvent
    }
  }
}

export async function* streamQuery(
  question: string,
  history?: { role: string; content: string }[],
): AsyncGenerator<QueryEvent> {
  const res = await fetch(`${BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, history }),
  })
  yield* streamSse(res)
}

export async function* streamExplain(entity: string): AsyncGenerator<QueryEvent> {
  const res = await fetch(`${BASE}/explain/${encodeURIComponent(entity)}`)
  yield* streamSse(res)
}

export async function* streamPath(source: string, target: string): AsyncGenerator<QueryEvent> {
  const res = await fetch(
    `${BASE}/path?source=${encodeURIComponent(source)}&target=${encodeURIComponent(target)}`,
  )
  yield* streamSse(res)
}
