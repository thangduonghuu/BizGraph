import { useState } from 'react'
import { Link, NavLink, useParams } from 'react-router-dom'
import { useProjects } from '../../api/hooks'
import { NewProjectModal } from './NewProjectModal'

function ProviderBadge({ provider }: { provider: 'ollama' | 'anthropic' }) {
  return provider === 'anthropic' ? (
    <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-700 dark:bg-amber-900/50 dark:text-amber-300">
      Cloud
    </span>
  ) : (
    <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300">
      Local
    </span>
  )
}

const NAV_ITEM_CLASS = ({ isActive }: { isActive: boolean }) =>
  `block rounded-lg px-2.5 py-1.5 text-sm ${
    isActive
      ? 'bg-accent-100 dark:bg-accent-900/40 text-accent-800 dark:text-accent-200 font-medium'
      : 'text-neutral-600 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800'
  }`

export function Sidebar() {
  const { projectId } = useParams<{ projectId: string }>()
  const projectsQuery = useProjects()
  const [showNewProject, setShowNewProject] = useState(false)
  const projects = projectsQuery.data ?? []

  return (
    <div className="w-64 shrink-0 h-full border-r border-neutral-200 dark:border-neutral-800 flex flex-col bg-neutral-50/60 dark:bg-neutral-800/40">
      <div className="px-4 h-14 flex items-center gap-2 border-b border-neutral-200 dark:border-neutral-800 shrink-0">
        <div className="h-6 w-6 rounded-md bg-accent-600 flex items-center justify-center text-white text-xs font-bold">
          B
        </div>
        <span className="font-semibold text-sm tracking-tight">BizGraph</span>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-3">
        <div>
          <div className="flex items-center justify-between px-1 mb-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-400">Projects</span>
            <button
              onClick={() => setShowNewProject(true)}
              className="text-neutral-400 hover:text-accent-600 dark:hover:text-accent-400 text-lg leading-none"
              aria-label="New project"
              title="New project"
            >
              +
            </button>
          </div>
          <div className="flex flex-col gap-0.5">
            {projects.map((p) => (
              <div key={p.id}>
                <Link
                  to={`/projects/${p.id}/explore`}
                  className={`flex items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-sm ${
                    p.id === projectId
                      ? 'bg-white dark:bg-neutral-800 shadow-sm font-medium'
                      : 'hover:bg-neutral-100 dark:hover:bg-neutral-800 text-neutral-700 dark:text-neutral-300'
                  }`}
                >
                  <span className="truncate">{p.name}</span>
                  <ProviderBadge provider={p.provider} />
                </Link>
                {p.id === projectId && (
                  <div className="ml-2 mt-0.5 mb-1 flex flex-col gap-0.5 border-l border-neutral-200 dark:border-neutral-700 pl-2">
                    <NavLink to={`/projects/${p.id}/explore`} className={NAV_ITEM_CLASS}>
                      Explore
                    </NavLink>
                    <NavLink to={`/projects/${p.id}/documents`} className={NAV_ITEM_CLASS}>
                      Documents
                    </NavLink>
                    <NavLink to={`/projects/${p.id}/settings`} className={NAV_ITEM_CLASS}>
                      Project settings
                    </NavLink>
                  </div>
                )}
              </div>
            ))}
            {projects.length === 0 && !projectsQuery.isLoading && (
              <button
                onClick={() => setShowNewProject(true)}
                className="text-left text-sm text-neutral-400 dark:text-neutral-500 px-2.5 py-1.5 hover:text-accent-600 dark:hover:text-accent-400"
              >
                + Create your first project
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="border-t border-neutral-200 dark:border-neutral-800 p-3 shrink-0">
        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-sm ${
              isActive
                ? 'bg-neutral-200 dark:bg-neutral-700 font-medium'
                : 'text-neutral-500 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800'
            }`
          }
        >
          ⚙️ Settings
        </NavLink>
      </div>

      {showNewProject && <NewProjectModal onClose={() => setShowNewProject(false)} />}
    </div>
  )
}
