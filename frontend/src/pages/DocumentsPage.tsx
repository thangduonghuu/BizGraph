import { useParams } from 'react-router-dom'
import { UploadPanel } from '../components/UploadPanel/UploadPanel'

export function DocumentsPage() {
  const { projectId } = useParams<{ projectId: string }>()
  return (
    <div className="flex-1 min-h-0 overflow-y-auto">
      <UploadPanel projectId={projectId!} />
    </div>
  )
}
