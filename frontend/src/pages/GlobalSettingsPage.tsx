import { Check } from 'lucide-react'
import { useState } from 'react'
import { useClearAnthropicKey, useSaveAnthropicKey, useSettings } from '../api/hooks'

export function GlobalSettingsPage() {
  const settingsQuery = useSettings()
  const saveKey = useSaveAnthropicKey()
  const clearKey = useClearAnthropicKey()
  const [keyInput, setKeyInput] = useState('')
  const [saved, setSaved] = useState(false)

  const keySet = settingsQuery.data?.anthropic_api_key_set ?? false

  async function handleSave() {
    if (!keyInput.trim()) return
    await saveKey.mutateAsync(keyInput.trim())
    setKeyInput('')
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="flex-1 min-h-0 overflow-y-auto">
      <div className="p-6 max-w-2xl mx-auto flex flex-col gap-6">
        <div>
          <h1 className="text-lg font-semibold">Settings</h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">
            App-wide settings shared across all projects.
          </p>
        </div>

        <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-5 flex flex-col gap-3">
          <div>
            <h2 className="text-sm font-semibold">Anthropic API key</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">
              Used by any project set to the Anthropic (cloud) provider. Stored locally on this machine, never sent
              anywhere except Anthropic's API.
            </p>
          </div>

          {keySet ? (
            <div className="flex items-center gap-3">
              <span className="text-sm inline-flex items-center gap-1.5 text-emerald-700 dark:text-emerald-400">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> API key set
              </span>
              <button
                onClick={() => clearKey.mutate()}
                disabled={clearKey.isPending}
                className="text-xs text-neutral-400 hover:text-red-600 dark:hover:text-red-400"
              >
                Clear
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <input
                type="password"
                value={keyInput}
                onChange={(e) => setKeyInput(e.target.value)}
                placeholder="sk-ant-..."
                className="flex-1 rounded-lg border border-neutral-300 dark:border-neutral-600 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-accent-400/60 focus:border-accent-400"
              />
              <button
                onClick={handleSave}
                disabled={!keyInput.trim() || saveKey.isPending}
                className="rounded-lg bg-accent-600 hover:bg-accent-700 text-white text-sm font-medium px-4 py-2 disabled:opacity-40 transition-colors shrink-0"
              >
                {saveKey.isPending ? 'Saving…' : 'Save'}
              </button>
            </div>
          )}
          {saved && (
            <span className="text-xs text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <Check size={13} /> Saved
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
