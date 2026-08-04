import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import {
  clearAnthropicApiKey,
  createProject,
  deleteDocument,
  deleteProject,
  fetchDocuments,
  fetchGraph,
  fetchHealth,
  fetchJobStatus,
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

/** Polls a job until it reaches done/error, then invalidates the graph +
 * documents so the UI picks up the fresh graph.json / manifest. */
export function useJob(projectId: string) {
  const [jobId, setJobId] = useState<string | null>(null)
  const qc = useQueryClient()

  const jobQuery = useQuery({
    queryKey: ['job', projectId, jobId],
    queryFn: () => fetchJobStatus(projectId, jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status === 'done' || status === 'error') return false
      return 1500
    },
  })

  const jobDone = jobQuery.data?.status === 'done' || jobQuery.data?.status === 'error'
  useEffect(() => {
    if (!jobDone) return
    qc.invalidateQueries({ queryKey: ['graph', projectId] })
    qc.invalidateQueries({ queryKey: ['documents', projectId] })
    qc.invalidateQueries({ queryKey: ['suggested-questions', projectId] })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobDone, jobId, projectId])

  const rebuild = useMutation({
    mutationFn: () => triggerRebuild(projectId),
    onSuccess: (data) => setJobId(data.job_id),
  })
  const update = useMutation({
    mutationFn: () => triggerUpdate(projectId),
    onSuccess: (data) => setJobId(data.job_id),
  })

  return { jobId, job: jobQuery.data, rebuild, update }
}

export type { Project }
