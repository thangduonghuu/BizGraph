import { Cloud, Lock } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useCreateProject, useSettings } from '../../api/hooks'
import type { Provider } from '../../api/types'
import { ANTHROPIC_MODELS } from '../../constants'
import { Modal } from './Modal'

interface Props {
  onClose: () => void
}

export function NewProjectModal({ onClose }: Props) {
  const [name, setName] = useState('')
  const [provider, setProvider] = useState<Provider>('ollama')
  const [anthropicModel, setAnthropicModel] = useState(ANTHROPIC_MODELS[0])
  const settings = useSettings()
  const createProject = useCreateProject()
  const navigate = useNavigate()

  const anthropicKeyMissing = provider === 'anthropic' && settings.data && !settings.data.anthropic_api_key_set

  async function handleCreate() {
    if (!name.trim()) return
    const project = await createProject.mutateAsync({
      name: name.trim(),
      provider,
      ...(provider === 'anthropic' ? { anthropic_model: anthropicModel } : {}),
    })
    onClose()
    navigate(`/projects/${project.id}/explore`)
  }

  return (
    <Modal title="New project" onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          handleCreate()
        }}
        className="flex flex-col gap-4"
      >
        <div>
          <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1 block">Name</label>
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Q3 Vendor Review"
            className="w-full rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 focus:border-accent-400"
          />
        </div>

        <div>
          <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1.5 block">
            Where should this project's documents be processed?
          </label>
          <div className="flex flex-col gap-2">
            <label className="flex items-start gap-2.5 rounded-lg border border-neutral-200 dark:border-neutral-700 p-3 cursor-pointer has-[:checked]:border-emerald-400 has-[:checked]:bg-emerald-50 dark:has-[:checked]:bg-emerald-950/20">
              <input
                type="radio"
                name="provider"
                checked={provider === 'ollama'}
                onChange={() => setProvider('ollama')}
                className="mt-0.5"
              />
              <span>
                <span className="text-sm font-medium flex items-center gap-1.5">
                  <Lock size={14} className="text-emerald-600 dark:text-emerald-400" /> Local (Ollama)
                </span>
                <span className="text-xs text-neutral-500 dark:text-neutral-400">
                  Nothing leaves your machine. Default and recommended.
                </span>
              </span>
            </label>
            <label className="flex items-start gap-2.5 rounded-lg border border-neutral-200 dark:border-neutral-700 p-3 cursor-pointer has-[:checked]:border-amber-400 has-[:checked]:bg-amber-50 dark:has-[:checked]:bg-amber-950/20">
              <input
                type="radio"
                name="provider"
                checked={provider === 'anthropic'}
                onChange={() => setProvider('anthropic')}
                className="mt-0.5"
              />
              <span>
                <span className="text-sm font-medium flex items-center gap-1.5">
                  <Cloud size={14} className="text-amber-600 dark:text-amber-400" /> Cloud (Anthropic)
                </span>
                <span className="text-xs text-neutral-500 dark:text-neutral-400">
                  Documents and questions are sent to Anthropic's API.
                </span>
              </span>
            </label>
          </div>
        </div>

        {provider === 'anthropic' && (
          <div>
            <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1 block">Model</label>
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

        {anthropicKeyMissing && (
          <div className="text-xs rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-700 dark:text-amber-300 px-3 py-2">
            No Anthropic API key configured yet. You can still create this project — add the key in{' '}
            <button
              type="button"
              onClick={() => {
                onClose()
                navigate('/settings')
              }}
              className="underline font-medium"
            >
              Settings
            </button>{' '}
            before using it.
          </div>
        )}

        <button
          type="submit"
          disabled={!name.trim() || createProject.isPending}
          className="rounded-lg bg-accent-600 hover:bg-accent-700 text-white text-sm font-medium px-4 py-2 disabled:opacity-40 transition-colors"
        >
          {createProject.isPending ? 'Creating…' : 'Create project'}
        </button>
      </form>
    </Modal>
  )
}
