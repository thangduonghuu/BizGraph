import type {
  AppSettings,
  DocumentRecord,
  Graph,
  HealthStatus,
  JobProgress,
  Project,
  Provider,
  QueryEvent,
  SuggestedQuestion,
} from './types'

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

// --- Projects ---------------------------------------------------------

export function fetchProjects() {
  return json<Project[]>('/projects')
}

export function createProject(params: {
  name: string
  provider?: Provider
  extract_model?: string
  chat_model?: string
  embed_model?: string
  anthropic_model?: string
}) {
  return json<Project>('/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  })
}

export function fetchProject(projectId: string) {
  return json<Project>(`/projects/${projectId}`)
}

export function updateProject(
  projectId: string,
  changes: Partial<Pick<Project, 'name' | 'provider' | 'extract_model' | 'chat_model' | 'embed_model' | 'anthropic_model'>>,
) {
  return json<Project>(`/projects/${projectId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })
}

export function deleteProject(projectId: string) {
  return json<{ deleted: string }>(`/projects/${projectId}`, { method: 'DELETE' })
}

// --- App settings -------------------------------------------------------

export function fetchSettings() {
  return json<AppSettings>('/settings')
}

export function saveAnthropicApiKey(anthropic_api_key: string) {
  return json<AppSettings>('/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ anthropic_api_key }),
  })
}

export function clearAnthropicApiKey() {
  return json<AppSettings>('/settings/anthropic-key', { method: 'DELETE' })
}

// --- Documents (project-scoped) -----------------------------------------

export function fetchDocuments(projectId: string) {
  return json<DocumentRecord[]>(`/projects/${projectId}/documents`)
}

export async function uploadDocument(projectId: string, file: File): Promise<DocumentRecord> {
  const form = new FormData()
  form.append('file', file)
  return json<DocumentRecord>(`/projects/${projectId}/documents`, { method: 'POST', body: form })
}

export function deleteDocument(projectId: string, docId: string) {
  return json<{ deleted: string }>(`/projects/${projectId}/documents/${docId}`, { method: 'DELETE' })
}

export function triggerRebuild(projectId: string) {
  return json<{ job_id: string }>(`/projects/${projectId}/rebuild`, { method: 'POST' })
}

export function triggerUpdate(projectId: string) {
  return json<{ job_id: string }>(`/projects/${projectId}/update`, { method: 'POST' })
}

/** Most recent rebuild/update job for this project, or null if none has run
 * yet — lets the UI recover "still processing" state after a reload. */
export function fetchCurrentJob(projectId: string) {
  return json<JobProgress | null>(`/projects/${projectId}/jobs/current`)
}

// --- Graph (project-scoped) -----------------------------------------------

export function fetchGraph(projectId: string) {
  return json<Graph>(`/projects/${projectId}/graph`)
}

export function fetchSuggestedQuestions(projectId: string) {
  return json<SuggestedQuestion[]>(`/projects/${projectId}/suggested-questions`)
}

// --- Query (project-scoped, streaming) -----------------------------------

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
  projectId: string,
  question: string,
  history?: { role: string; content: string }[],
): AsyncGenerator<QueryEvent> {
  const res = await fetch(`${BASE}/projects/${projectId}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, history }),
  })
  yield* streamSse(res)
}

export async function* streamExplain(projectId: string, entity: string): AsyncGenerator<QueryEvent> {
  const res = await fetch(`${BASE}/projects/${projectId}/explain/${encodeURIComponent(entity)}`)
  yield* streamSse(res)
}

export async function* streamPath(projectId: string, source: string, target: string): AsyncGenerator<QueryEvent> {
  const res = await fetch(
    `${BASE}/projects/${projectId}/path?source=${encodeURIComponent(source)}&target=${encodeURIComponent(target)}`,
  )
  yield* streamSse(res)
}
