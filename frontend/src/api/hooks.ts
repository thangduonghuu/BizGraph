import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import {
  clearAnthropicApiKey,
  createProject,
  deleteDocument,
  deleteProject,
  fetchCurrentJob,
  fetchDocuments,
  fetchGraph,
  fetchHealth,
  fetchProject,
  fetchProjects,
  fetchSettings,
  fetchSuggestedQuestions,
  saveAnthropicApiKey,
  triggerRebuild,
  triggerUpdate,
  updateProject,
  uploadDocument,
} from './client'
import type { Project } from './types'

export function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: fetchHealth, refetchInterval: 15000 })
}

// --- Projects ---------------------------------------------------------

export function useProjects() {
  return useQuery({ queryKey: ['projects'], queryFn: fetchProjects })
}

export function useProject(projectId: string | undefined) {
  return useQuery({
    queryKey: ['project', projectId],
    queryFn: () => fetchProject(projectId!),
    enabled: !!projectId,
  })
}

export function useCreateProject() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: createProject,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['projects'] }),
  })
}

export function useUpdateProject(projectId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (changes: Parameters<typeof updateProject>[1]) => updateProject(projectId, changes),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['projects'] })
      qc.invalidateQueries({ queryKey: ['project', projectId] })
    },
  })
}

export function useDeleteProject() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: deleteProject,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['projects'] }),
  })
}

// --- App settings -------------------------------------------------------

export function useSettings() {
  return useQuery({ queryKey: ['settings'], queryFn: fetchSettings })
}

export function useSaveAnthropicKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: saveAnthropicApiKey,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings'] }),
  })
}

export function useClearAnthropicKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: clearAnthropicApiKey,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings'] }),
  })
}

// --- Documents (project-scoped) -----------------------------------------

export function useDocuments(projectId: string) {
  return useQuery({ queryKey: ['documents', projectId], queryFn: () => fetchDocuments(projectId) })
}

export function useGraph(projectId: string) {
  return useQuery({ queryKey: ['graph', projectId], queryFn: () => fetchGraph(projectId) })
}

export function useSuggestedQuestions(projectId: string) {
  return useQuery({
    queryKey: ['suggested-questions', projectId],
    queryFn: () => fetchSuggestedQuestions(projectId),
  })
}

export function useUploadDocument(projectId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => uploadDocument(projectId, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents', projectId] }),
  })
}

export function useDeleteDocument(projectId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (docId: string) => deleteDocument(projectId, docId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents', projectId] }),
  })
}

/** Tracks the project's most recent rebuild/update job. Progress is read
 * from the server (not local component state), so "AI is still working"
 * survives page reloads and navigating away and back — not just the
 * browser tab that clicked the button. Polls quickly while a job is
 * in flight, stops once it settles, and flags `justFinished` for a few
 * seconds afterward so a fast job doesn't flash by unnoticed. */
export function useJob(projectId: string) {
  const qc = useQueryClient()
  const wasRunningRef = useRef(false)
  const [justFinished, setJustFinished] = useState(false)

  const jobQuery = useQuery({
    queryKey: ['job', projectId],
    queryFn: () => fetchCurrentJob(projectId),
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'pending' || status === 'running' ? 1500 : false
    },
  })

  const job = jobQuery.data ?? null
  const running = job?.status === 'pending' || job?.status === 'running'

  useEffect(() => {
    if (wasRunningRef.current && !running) {
      qc.invalidateQueries({ queryKey: ['graph', projectId] })
      qc.invalidateQueries({ queryKey: ['documents', projectId] })
      qc.invalidateQueries({ queryKey: ['suggested-questions', projectId] })
      setJustFinished(true)
      const timer = setTimeout(() => setJustFinished(false), 4000)
      return () => clearTimeout(timer)
    }
    wasRunningRef.current = running
    return undefined
  }, [running, qc, projectId])

  const rebuild = useMutation({
    mutationFn: () => triggerRebuild(projectId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['job', projectId] }),
  })
  const update = useMutation({
    mutationFn: () => triggerUpdate(projectId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['job', projectId] }),
  })

  return { job, running, justFinished, rebuild, update }
}

export type { Project }
