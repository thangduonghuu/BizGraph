import { Check, Cloud, Lock } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useDeleteProject, useProject, useSettings, useUpdateProject } from '../api/hooks'
import type { Provider } from '../api/types'
import { Modal } from '../components/Sidebar/Modal'

const ANTHROPIC_MODELS = ['claude-opus-5', 'claude-sonnet-5', 'claude-haiku-4-5']

function DeleteProjectModal({ name, onCancel, onConfirm, deleting }: { name: string; onCancel: () => void; onConfirm: () => void; deleting: boolean }) {
  return (
    <Modal title="Delete project" onClose={onCancel}>
      <p className="text-sm text-neutral-600 dark:text-neutral-300 mb-4">
        This permanently deletes <span className="font-medium">{name}</span> — all uploaded documents, extractions,
        and the graph. This can't be undone.
      </p>
      <div className="flex justify-end gap-2">
        <button
          onClick={onCancel}
          className="rounded-lg border border-neutral-300 dark:border-neutral-600 text-sm px-3.5 py-2 hover:bg-neutral-50 dark:hover:bg-neutral-800"
        >
          Cancel
        </button>
        <button
          onClick={onConfirm}
          disabled={deleting}
          className="rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-medium px-3.5 py-2 disabled:opacity-50"
        >
          {deleting ? 'Deleting…' : 'Delete project'}
        </button>
      </div>
    </Modal>
  )
}

export function ProjectSettingsPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const projectQuery = useProject(projectId)
  const settingsQuery = useSettings()
  const updateProject = useUpdateProject(projectId!)
  const deleteProject = useDeleteProject()
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [provider, setProvider] = useState<Provider>('ollama')
  const [extractModel, setExtractModel] = useState('')
  const [chatModel, setChatModel] = useState('')
  const [embedModel, setEmbedModel] = useState('')
  const [anthropicModel, setAnthropicModel] = useState('claude-opus-5')
  const [showDelete, setShowDelete] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (!projectQuery.data) return
    setName(projectQuery.data.name)
    setProvider(projectQuery.data.provider)
    setExtractModel(projectQuery.data.extract_model)
    setChatModel(projectQuery.data.chat_model)
    setEmbedModel(projectQuery.data.embed_model)
    setAnthropicModel(projectQuery.data.anthropic_model)
  }, [projectQuery.data])

  if (!projectQuery.data) {
    return <div className="flex-1 flex items-center justify-center text-sm text-neutral-400">Loading…</div>
  }

  const anthropicKeyMissing = provider === 'anthropic' && settingsQuery.data && !settingsQuery.data.anthropic_api_key_set

  async function handleSave() {
    await updateProject.mutateAsync({
      name,
      provider,
      extract_model: extractModel,
      chat_model: chatModel,
      embed_model: embedModel,
      anthropic_model: anthropicModel,
    })
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="flex-1 min-h-0 overflow-y-auto">
      <div className="p-6 max-w-2xl mx-auto flex flex-col gap-6">
        <div>
          <h1 className="text-lg font-semibold">Project settings</h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">{projectQuery.data.name}</p>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">Name</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 focus:border-accent-400"
          />
        </div>

        <div className="flex flex-col gap-2">
          <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">LLM provider</label>
          <div className="flex gap-2">
            <button
              onClick={() => setProvider('ollama')}
              className={`flex-1 rounded-lg border px-3 py-2.5 text-sm text-left ${
                provider === 'ollama'
                  ? 'border-emerald-400 bg-emerald-50 dark:bg-emerald-950/20'
                  : 'border-neutral-200 dark:border-neutral-700'
              }`}
            >
              <div className="font-medium flex items-center gap-1.5">
                <Lock size={14} className="text-emerald-600 dark:text-emerald-400" /> Local (Ollama)
              </div>
              <div className="text-xs text-neutral-500 dark:text-neutral-400">Nothing leaves your machine.</div>
            </button>
            <button
              onClick={() => setProvider('anthropic')}
              className={`flex-1 rounded-lg border px-3 py-2.5 text-sm text-left ${
                provider === 'anthropic'
                  ? 'border-amber-400 bg-amber-50 dark:bg-amber-950/20'
                  : 'border-neutral-200 dark:border-neutral-700'
              }`}
            >
              <div className="font-medium flex items-center gap-1.5">
                <Cloud size={14} className="text-amber-600 dark:text-amber-400" /> Cloud (Anthropic)
              </div>
              <div className="text-xs text-neutral-500 dark:text-neutral-400">Sent to Anthropic's API.</div>
            </button>
          </div>
          {provider === 'anthropic' && (
            <p className="text-xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 rounded-lg px-3 py-2">
              Documents and questions in this project are sent to Anthropic's API.
              {anthropicKeyMissing && (
                <>
                  {' '}No API key configured —{' '}
                  <button onClick={() => navigate('/settings')} className="underline font-medium">
                    add one in Settings
                  </button>
                  .
                </>
              )}
            </p>
          )}
        </div>

        {provider === 'ollama' ? (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">Extract model</label>
              <input
                value={extractModel}
                onChange={(e) => setExtractModel(e.target.value)}
                className="rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60"
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">Chat model</label>
              <input
                value={chatModel}
                onChange={(e) => setChatModel(e.target.value)}
                className="rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60"
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">Embed model</label>
              <input
                value={embedModel}
                onChange={(e) => setEmbedModel(e.target.value)}
                className="rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60"
              />
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400">Model</label>
            <select
              value={anthropicModel}
              onChange={(e) => setAnthropicModel(e.target.value)}
              className="rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 w-fit"
            >
              {ANTHROPIC_MODELS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={updateProject.isPending || !name.trim()}
            className="rounded-lg bg-accent-600 hover:bg-accent-700 text-white text-sm font-medium px-4 py-2 disabled:opacity-40 transition-colors"
          >
            {updateProject.isPending ? 'Saving…' : 'Save changes'}
          </button>
          {saved && (
            <span className="text-xs text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <Check size={13} /> Saved
            </span>
          )}
        </div>

        <div className="border-t border-neutral-200 dark:border-neutral-800 pt-5">
          <h2 className="text-sm font-semibold text-red-600 dark:text-red-400 mb-2">Danger zone</h2>
          <button
            onClick={() => setShowDelete(true)}
            className="rounded-lg border border-red-300 dark:border-red-800 text-red-600 dark:text-red-400 text-sm font-medium px-3.5 py-2 hover:bg-red-50 dark:hover:bg-red-950/30"
          >
            Delete this project
          </button>
        </div>
      </div>

      {showDelete && (
        <DeleteProjectModal
          name={projectQuery.data.name}
          deleting={deleteProject.isPending}
          onCancel={() => setShowDelete(false)}
          onConfirm={async () => {
            await deleteProject.mutateAsync(projectId!)
            navigate('/')
          }}
        />
      )}
    </div>
  )
}
