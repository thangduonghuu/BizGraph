import { ChevronsLeft, ChevronsRight, Plus, Settings } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, useParams } from 'react-router-dom'
import { useProjects } from '../../api/hooks'
import { LogoBadge } from '../Logo/Logo'
import { NewProjectModal } from './NewProjectModal'

const COLLAPSED_KEY = 'bizgraph:sidebarCollapsed'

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

function ProviderDot({ provider }: { provider: 'ollama' | 'anthropic' }) {
  return (
    <span
      className={`absolute -right-0.5 -bottom-0.5 h-2 w-2 rounded-full ring-2 ring-neutral-50 dark:ring-neutral-900 ${
        provider === 'anthropic' ? 'bg-amber-500' : 'bg-emerald-500'
      }`}
    />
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
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSED_KEY) === '1')
  const projects = projectsQuery.data ?? []

  function toggleCollapsed() {
    setCollapsed((prev) => {
      localStorage.setItem(COLLAPSED_KEY, prev ? '0' : '1')
      return !prev
    })
  }

  if (collapsed) {
    return (
      <div className="w-14 shrink-0 h-full border-r border-neutral-200 dark:border-neutral-800 flex flex-col items-center bg-neutral-50/60 dark:bg-neutral-800/40 py-3 gap-3">
        <LogoBadge size={24} />
        <button
          onClick={toggleCollapsed}
          className="h-6 w-6 rounded-md flex items-center justify-center text-neutral-400 hover:bg-neutral-200 dark:hover:bg-neutral-700 hover:text-neutral-700 dark:hover:text-neutral-200"
          title="Expand sidebar"
          aria-label="Expand sidebar"
        >
          <ChevronsRight size={14} />
        </button>

        <div className="flex-1 overflow-y-auto flex flex-col gap-2 w-full items-center pt-1">
          {projects.map((p) => (
            <Link
              key={p.id}
              to={`/projects/${p.id}/explore`}
              title={p.name}
              className={`relative h-8 w-8 rounded-full flex items-center justify-center text-xs font-semibold shrink-0 ${
                p.id === projectId
                  ? 'bg-white dark:bg-neutral-700 shadow-sm ring-2 ring-accent-400 text-neutral-800 dark:text-neutral-100'
                  : 'bg-neutral-200 dark:bg-neutral-700 text-neutral-600 dark:text-neutral-300 hover:bg-neutral-300 dark:hover:bg-neutral-600'
              }`}
            >
              {p.name.trim().charAt(0).toUpperCase() || '?'}
              <ProviderDot provider={p.provider} />
            </Link>
          ))}
          <button
            onClick={() => setShowNewProject(true)}
            className="h-8 w-8 rounded-full flex items-center justify-center text-neutral-400 hover:text-accent-600 dark:hover:text-accent-400 hover:bg-neutral-200 dark:hover:bg-neutral-700"
            aria-label="New project"
            title="New project"
          >
            <Plus size={16} />
          </button>
        </div>

        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `h-8 w-8 rounded-md flex items-center justify-center shrink-0 ${
              isActive
                ? 'bg-neutral-200 dark:bg-neutral-700'
                : 'text-neutral-500 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800'
            }`
          }
          title="Settings"
        >
          <Settings size={16} />
        </NavLink>

        {showNewProject && <NewProjectModal onClose={() => setShowNewProject(false)} />}
      </div>
    )
  }

  return (
    <div className="w-56 shrink-0 h-full border-r border-neutral-200 dark:border-neutral-800 flex flex-col bg-neutral-50/60 dark:bg-neutral-800/40">
      <div className="px-3 h-14 flex items-center gap-2 border-b border-neutral-200 dark:border-neutral-800 shrink-0">
        <LogoBadge size={24} />
        <span className="font-semibold text-sm tracking-tight flex-1 truncate">BizGraph</span>
        <button
          onClick={toggleCollapsed}
          className="h-6 w-6 rounded-md flex items-center justify-center text-neutral-400 hover:bg-neutral-200 dark:hover:bg-neutral-700 hover:text-neutral-700 dark:hover:text-neutral-200 shrink-0"
          title="Collapse sidebar"
          aria-label="Collapse sidebar"
        >
          <ChevronsLeft size={14} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-3">
        <div>
          <div className="flex items-center justify-between px-1 mb-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-400">Projects</span>
            <button
              onClick={() => setShowNewProject(true)}
              className="text-neutral-400 hover:text-accent-600 dark:hover:text-accent-400"
              aria-label="New project"
              title="New project"
            >
              <Plus size={16} />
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
          <Settings size={15} /> Settings
        </NavLink>
      </div>

      {showNewProject && <NewProjectModal onClose={() => setShowNewProject(false)} />}
    </div>
  )
}
