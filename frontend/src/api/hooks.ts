import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import {
  deleteDocument,
  fetchDocuments,
  fetchGraph,
  fetchHealth,
  fetchJobStatus,
  fetchSuggestedQuestions,
  triggerRebuild,
  triggerUpdate,
  uploadDocument,
} from './client'

export function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: fetchHealth, refetchInterval: 15000 })
}

export function useDocuments() {
  return useQuery({ queryKey: ['documents'], queryFn: fetchDocuments })
}

export function useGraph() {
  return useQuery({ queryKey: ['graph'], queryFn: fetchGraph })
}

export function useSuggestedQuestions() {
  return useQuery({ queryKey: ['suggested-questions'], queryFn: fetchSuggestedQuestions })
}

export function useUploadDocument() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: uploadDocument,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents'] }),
  })
}

export function useDeleteDocument() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents'] }),
  })
}

/** Polls a job until it reaches done/error, then invalidates the graph +
 * documents so the UI picks up the fresh graph.json / manifest. */
export function useJob() {
  const [jobId, setJobId] = useState<string | null>(null)
  const qc = useQueryClient()

  const jobQuery = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => fetchJobStatus(jobId!),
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
    qc.invalidateQueries({ queryKey: ['graph'] })
    qc.invalidateQueries({ queryKey: ['documents'] })
    qc.invalidateQueries({ queryKey: ['suggested-questions'] })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobDone, jobId])

  const rebuild = useMutation({
    mutationFn: triggerRebuild,
    onSuccess: (data) => setJobId(data.job_id),
  })
  const update = useMutation({
    mutationFn: triggerUpdate,
    onSuccess: (data) => setJobId(data.job_id),
  })

  return { jobId, job: jobQuery.data, rebuild, update }
}
