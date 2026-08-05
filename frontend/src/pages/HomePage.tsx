import { Share2 } from 'lucide-react'
import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { useProjects } from '../api/hooks'
import { NewProjectModal } from '../components/Sidebar/NewProjectModal'

const LAST_PROJECT_KEY = 'bizgraph:lastProjectId'

export function HomePage() {
  const projectsQuery = useProjects()
  const [showNewProject, setShowNewProject] = useState(false)

  if (projectsQuery.isLoading) {
    return <div className="flex-1 flex items-center justify-center text-sm text-neutral-400">Loading…</div>
  }

  const projects = projectsQuery.data ?? []
  const lastId = localStorage.getItem(LAST_PROJECT_KEY)
  const target = projects.find((p) => p.id === lastId) ?? projects[0]

  if (target) {
    return <Navigate to={`/projects/${target.id}/explore`} replace />
  }

  return (
    <div className="flex-1 flex items-center justify-center px-8">
      <div className="text-center max-w-sm">
        <Share2 size={32} className="mx-auto mb-3 text-accent-500" strokeWidth={1.5} />
        <h1 className="text-lg font-semibold mb-1">No projects yet</h1>
        <p className="text-sm text-neutral-500 dark:text-neutral-400 mb-4">
          Create a project to start uploading documents and building a knowledge graph.
        </p>
        <button
          onClick={() => setShowNewProject(true)}
          className="rounded-lg bg-accent-600 hover:bg-accent-700 text-white text-sm font-medium px-4 py-2 transition-colors"
        >
          Create your first project
        </button>
      </div>
      {showNewProject && <NewProjectModal onClose={() => setShowNewProject(false)} />}
    </div>
  )
}

export function rememberLastProject(projectId: string) {
  localStorage.setItem(LAST_PROJECT_KEY, projectId)
}
