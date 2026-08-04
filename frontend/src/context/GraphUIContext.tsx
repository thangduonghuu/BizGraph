import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'

export interface GraphFilters {
  types: Set<string>
  communityIds: Set<number>
  confidences: Set<string>
  search: string
}

export interface HighlightedSubgraph {
  nodes: string[]
  edges: string[]
}

interface GraphUIState {
  selectedNodeId: string | null
  setSelectedNodeId: (id: string | null) => void
  highlighted: HighlightedSubgraph | null
  setHighlighted: (h: HighlightedSubgraph | null) => void
  filters: GraphFilters
  setFilters: (f: GraphFilters) => void
}

const defaultFilters: GraphFilters = {
  types: new Set(),
  communityIds: new Set(),
  confidences: new Set(),
  search: '',
}

const GraphUIContext = createContext<GraphUIState | null>(null)

export function GraphUIProvider({ children }: { children: ReactNode }) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)
  const [highlighted, setHighlighted] = useState<HighlightedSubgraph | null>(null)
  const [filters, setFilters] = useState<GraphFilters>(defaultFilters)

  const value = useMemo(
    () => ({ selectedNodeId, setSelectedNodeId, highlighted, setHighlighted, filters, setFilters }),
    [selectedNodeId, highlighted, filters],
  )

  return <GraphUIContext.Provider value={value}>{children}</GraphUIContext.Provider>
}

export function useGraphUI(): GraphUIState {
  const ctx = useContext(GraphUIContext)
  if (!ctx) throw new Error('useGraphUI must be used within GraphUIProvider')
  return ctx
}
