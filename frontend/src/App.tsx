import { useState } from 'react'
import { useGraph } from './api/hooks'
import { ChatPanel } from './components/ChatPanel/ChatPanel'
import { GraphViewer } from './components/GraphViewer/GraphViewer'
import { UploadPanel } from './components/UploadPanel/UploadPanel'

type Tab = 'explore' | 'documents'

function App() {
  const graphQuery = useGraph()
  const [tab, setTab] = useState<Tab>('explore')
  const stats = graphQuery.data?.stats

  return (
    <div className="h-screen flex flex-col bg-white dark:bg-neutral-950 text-neutral-900 dark:text-neutral-100">
      <header className="border-b border-neutral-200 dark:border-neutral-800 px-4 h-14 flex items-center gap-5 shrink-0">
        <div className="flex items-center gap-2">
          <div className="h-6 w-6 rounded-md bg-purple-600 flex items-center justify-center text-white text-xs font-bold">
            B
          </div>
          <span className="font-semibold text-sm tracking-tight">BizGraph</span>
        </div>

        <nav className="flex items-center gap-1 bg-neutral-100 dark:bg-neutral-900 rounded-full p-0.5 text-sm">
          {(
            [
              ['explore', 'Explore'],
              ['documents', 'Documents'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`rounded-full px-3 py-1 transition-colors ${
                tab === key
                  ? 'bg-white dark:bg-neutral-700 shadow-sm font-medium text-neutral-900 dark:text-neutral-50'
                  : 'text-neutral-500 dark:text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200'
              }`}
            >
              {label}
            </button>
          ))}
        </nav>

        {stats && stats.node_count > 0 && (
          <div className="ml-auto text-xs text-neutral-400 dark:text-neutral-500">
            {stats.node_count} entities · {stats.edge_count} relationships
          </div>
        )}
      </header>
      <main className="flex-1 min-h-0 flex overflow-y-auto">
        {tab === 'documents' ? (
          <div className="flex-1 overflow-y-auto">
            <UploadPanel />
          </div>
        ) : (
          <>
            <div className="w-[400px] shrink-0 border-r border-neutral-200 dark:border-neutral-800">
              <ChatPanel />
            </div>
            <div className="flex-1 min-w-0">
              {graphQuery.data && graphQuery.data.nodes.length > 0 ? (
                <GraphViewer graph={graphQuery.data} />
              ) : (
                <div className="h-full flex items-center justify-center px-8">
                  <div className="text-center max-w-sm">
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">
                      {graphQuery.isLoading ? 'Loading graph…' : 'No graph yet.'}
                    </p>
                    {!graphQuery.isLoading && (
                      <p className="text-sm text-neutral-400 dark:text-neutral-500 mt-1">
                        Go to{' '}
                        <button onClick={() => setTab('documents')} className="text-purple-600 dark:text-purple-400 underline underline-offset-2">
                          Documents
                        </button>{' '}
                        to upload files and build the graph.
                      </p>
                    )}
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  )
}

export default App
