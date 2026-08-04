import { Link, useParams } from 'react-router-dom'
import { useGraph, useProject } from '../api/hooks'
import { ChatPanel } from '../components/ChatPanel/ChatPanel'
import { GraphViewer } from '../components/GraphViewer/GraphViewer'

export function ExplorePage() {
  const { projectId } = useParams<{ projectId: string }>()
  const graphQuery = useGraph(projectId!)
  const projectQuery = useProject(projectId)
  const stats = graphQuery.data?.stats

  return (
    <div className="flex-1 min-h-0 flex flex-col">
      <div className="h-11 shrink-0 border-b border-neutral-200 dark:border-neutral-800 px-4 flex items-center gap-3">
        <span className="text-sm font-medium truncate">{projectQuery.data?.name}</span>
        {stats && stats.node_count > 0 && (
          <span className="text-xs text-neutral-400 dark:text-neutral-500">
            {stats.node_count} entities · {stats.edge_count} relationships
          </span>
        )}
      </div>
      <div className="flex-1 min-h-0 flex">
        <div className="w-[400px] shrink-0 border-r border-neutral-200 dark:border-neutral-800">
          <ChatPanel key={projectId} projectId={projectId!} />
        </div>
        <div className="flex-1 min-w-0">
          {graphQuery.data && graphQuery.data.nodes.length > 0 ? (
            <GraphViewer key={projectId} graph={graphQuery.data} />
          ) : (
            <div className="h-full flex items-center justify-center px-8">
              <div className="text-center max-w-sm">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">
                  {graphQuery.isLoading ? 'Loading graph…' : 'No graph yet.'}
                </p>
                {!graphQuery.isLoading && (
                  <p className="text-sm text-neutral-400 dark:text-neutral-500 mt-1">
                    Go to{' '}
                    <Link
                      to={`/projects/${projectId}/documents`}
                      className="text-accent-600 dark:text-accent-400 underline underline-offset-2"
                    >
                      Documents
                    </Link>{' '}
                    to upload files and build the graph.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
