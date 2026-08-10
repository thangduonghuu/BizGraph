import { useEffect } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes, useParams } from 'react-router-dom'
import { JobStatusBar } from './components/JobStatusBar/JobStatusBar'
import { Sidebar } from './components/Sidebar/Sidebar'
import { DocumentsPage } from './pages/DocumentsPage'
import { ExplorePage } from './pages/ExplorePage'
import { GlobalSettingsPage } from './pages/GlobalSettingsPage'
import { HomePage, rememberLastProject } from './pages/HomePage'
import { ProjectSettingsPage } from './pages/ProjectSettingsPage'

function ProjectLayout() {
  const { projectId } = useParams<{ projectId: string }>()
  useEffect(() => {
    if (projectId) rememberLastProject(projectId)
  }, [projectId])
  return <Outlet />
}

function AppShell() {
  return (
    <div className="h-screen flex bg-neutral-50 dark:bg-neutral-900 text-neutral-800 dark:text-neutral-100">
      <Sidebar />
      <div className="flex-1 min-w-0 flex flex-col">
        <JobStatusBar />
        <Outlet />
      </div>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/settings" element={<GlobalSettingsPage />} />
          <Route path="/projects/:projectId" element={<ProjectLayout />}>
            <Route index element={<Navigate to="explore" replace />} />
            <Route path="explore" element={<ExplorePage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="settings" element={<ProjectSettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
