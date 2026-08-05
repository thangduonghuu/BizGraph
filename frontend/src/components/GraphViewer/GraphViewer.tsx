import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import ForceGraph2D, { type ForceGraphMethods, type NodeObject, type LinkObject } from 'react-force-graph-2d'
import type { Graph } from '../../api/types'
import { useGraphUI } from '../../context/GraphUIContext'
import { buildCommunityColorMap, CHART_SURFACE, LINK_INK, MUTED_OTHER, PRIMARY_INK, prefersDark, withAlpha } from './colors'
import { GraphFilters } from './GraphFilters'
import { GraphLegend } from './GraphLegend'
import { GraphSearchBox } from './GraphSearchBox'
import { NodeDetailPanel } from './NodeDetailPanel'

interface Props {
  graph: Graph
}

type FGNode = NodeObject<{ id: string; name: string; type: string; community_id: number | null; degree: number }>
type FGLink = LinkObject<FGNode, { relation: string; confidence: string; weight: number }>

const nodeRadius = (degree: number) => 4.5 + Math.sqrt(Math.max(0, degree) + 1) * 2.6

export function GraphViewer({ graph }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const fgRef = useRef<ForceGraphMethods<FGNode, FGLink> | undefined>(undefined)
  const [size, setSize] = useState({ width: 600, height: 400 })
  const [isDark, setIsDark] = useState(prefersDark())
  const [filtersOpen, setFiltersOpen] = useState(false)
  const { selectedNodeId, setSelectedNodeId, highlighted, filters } = useGraphUI()

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0]
      if (entry) setSize({ width: entry.contentRect.width, height: entry.contentRect.height })
    })
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const mql = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = () => setIsDark(mql.matches)
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [])

  const communityColors = useMemo(() => buildCommunityColorMap(graph.communities, isDark), [graph.communities, isDark])
  const surface = isDark ? CHART_SURFACE.dark : CHART_SURFACE.light
  const primaryInk = isDark ? PRIMARY_INK.dark : PRIMARY_INK.light
  const linkInk = isDark ? LINK_INK.dark : LINK_INK.light
  const mutedHex = isDark ? MUTED_OTHER.dark : MUTED_OTHER.light

  const activeFilterCount = filters.types.size + filters.communityIds.size + filters.confidences.size

  const visibleNodeIds = useMemo(() => {
    const q = filters.search.trim().toLowerCase()
    const ids = new Set<string>()
    for (const n of graph.nodes) {
      if (filters.types.size > 0 && !filters.types.has(n.type)) continue
      if (filters.communityIds.size > 0 && (n.community_id === null || !filters.communityIds.has(n.community_id))) continue
      if (q && !n.canonical_name.toLowerCase().includes(q)) continue
      ids.add(n.id)
    }
    return ids
  }, [graph.nodes, filters])

  const visibleEdges = useMemo(
    () =>
      graph.edges.filter(
        (e) =>
          visibleNodeIds.has(e.source) &&
          visibleNodeIds.has(e.target) &&
          (filters.confidences.size === 0 || filters.confidences.has(e.confidence)),
      ),
    [graph.edges, visibleNodeIds, filters.confidences],
  )

  const graphData = useMemo(() => {
    const nodes = graph.nodes
      .filter((n) => visibleNodeIds.has(n.id))
      .map((n) => ({ id: n.id, name: n.canonical_name, type: n.type, community_id: n.community_id, degree: n.degree }))
    const links = visibleEdges.map((e) => ({
      source: e.source,
      target: e.target,
      relation: e.relation,
      confidence: e.confidence,
      weight: e.weight,
    }))
    return { nodes, links }
  }, [graph.nodes, visibleEdges, visibleNodeIds])

  const highlightedNodeSet = useMemo(() => new Set(highlighted?.nodes ?? []), [highlighted])

  // Re-fit the view whenever the visible node/edge set changes (filters,
  // search, or a fresh graph load) — otherwise the simulation can settle
  // off-screen or too zoomed-in to read.
  useEffect(() => {
    const id = setTimeout(() => fgRef.current?.zoomToFit(400, 48), 350)
    return () => clearTimeout(id)
  }, [graphData])

  const paintNode = useCallback(
    (node: FGNode, ctx: CanvasRenderingContext2D, globalScale: number) => {
      const x = node.x ?? 0
      const y = node.y ?? 0
      const dimmed = highlightedNodeSet.size > 0 && !highlightedNodeSet.has(node.id as string)
      const isSelected = node.id === selectedNodeId
      const baseColor = communityColors.get(node.community_id ?? -1) ?? mutedHex
      const radius = nodeRadius(node.degree ?? 0)

      ctx.beginPath()
      ctx.arc(x, y, radius, 0, 2 * Math.PI, false)
      ctx.fillStyle = dimmed ? withAlpha(baseColor, 0.25) : baseColor
      ctx.fill()
      ctx.lineWidth = (isSelected ? 2.5 : 1) / globalScale
      ctx.strokeStyle = isSelected ? primaryInk : withAlpha(primaryInk, isDark ? 0.35 : 0.18)
      ctx.stroke()

      // Always-on direct labels (the dataset here is small enough — a few
      // dozen nodes — that labeling every node beats hover-only discovery).
      const label = node.name ?? ''
      const fontSize = 12 / globalScale
      ctx.font = `${isSelected ? 600 : 500} ${fontSize}px system-ui, sans-serif`
      const textWidth = ctx.measureText(label).width
      const padX = 4 / globalScale
      const padY = 2.5 / globalScale
      const labelY = y + radius + fontSize * 0.9

      ctx.fillStyle = dimmed ? withAlpha(surface, 0.5) : withAlpha(surface, 0.88)
      ctx.fillRect(x - textWidth / 2 - padX, labelY - fontSize / 2 - padY, textWidth + padX * 2, fontSize + padY * 2)

      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = dimmed ? withAlpha(primaryInk, 0.35) : primaryInk
      ctx.fillText(label, x, labelY)
    },
    [communityColors, highlightedNodeSet, isDark, mutedHex, primaryInk, selectedNodeId, surface],
  )

  const paintNodePointerArea = useCallback((node: FGNode, color: string, ctx: CanvasRenderingContext2D) => {
    const x = node.x ?? 0
    const y = node.y ?? 0
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(x, y, nodeRadius(node.degree ?? 0) + 2, 0, 2 * Math.PI, false)
    ctx.fill()
  }, [])

  return (
    <div className="flex h-full">
      <div className="flex-1 flex flex-col min-w-0">
        <div className="px-3 py-2 border-b border-neutral-200 dark:border-neutral-800 flex items-center gap-3 bg-neutral-50/60 dark:bg-neutral-800/40">
          <div className="w-56 shrink-0">
            <GraphSearchBox nodes={graph.nodes} />
          </div>
          <button
            onClick={() => setFiltersOpen((v) => !v)}
            className={`shrink-0 text-xs font-medium rounded-full border px-2.5 py-1 flex items-center gap-1.5 transition-colors ${
              filtersOpen || activeFilterCount > 0
                ? 'border-accent-300 dark:border-accent-600 bg-accent-50 dark:bg-accent-900/30 text-accent-700 dark:text-accent-300'
                : 'border-neutral-200 dark:border-neutral-700 text-neutral-500 dark:text-neutral-400 hover:border-neutral-300 dark:hover:border-neutral-600'
            }`}
          >
            Filters
            {activeFilterCount > 0 && (
              <span className="rounded-full bg-accent-600 text-white text-[10px] h-4 min-w-4 px-1 flex items-center justify-center">
                {activeFilterCount}
              </span>
            )}
            <span className="text-[10px] opacity-70">{filtersOpen ? '▲' : '▼'}</span>
          </button>
          <div className="flex-1" />
          <GraphLegend communities={graph.communities} />
        </div>
        {filtersOpen && (
          <div className="px-3 py-2.5 border-b border-neutral-200 dark:border-neutral-800 bg-neutral-50/60 dark:bg-neutral-800/40">
            <GraphFilters nodes={graph.nodes} communities={graph.communities} communityColors={communityColors} />
          </div>
        )}
        <div ref={containerRef} className="flex-1 min-h-0 relative" style={{ background: surface }}>
          <ForceGraph2D<FGNode, FGLink>
            ref={fgRef}
            width={size.width}
            height={size.height}
            backgroundColor={surface}
            graphData={graphData}
            nodeLabel={(n) => `${n.name} (${n.type}) · ${n.degree} connection${n.degree === 1 ? '' : 's'}`}
            nodeCanvasObject={paintNode}
            nodePointerAreaPaint={paintNodePointerArea}
            linkColor={(l) => {
              const s = typeof l.source === 'object' ? l.source.id : l.source
              const t = typeof l.target === 'object' ? l.target.id : l.target
              const dimmed = highlightedNodeSet.size > 0 && !(highlightedNodeSet.has(s as string) && highlightedNodeSet.has(t as string))
              return dimmed ? withAlpha(linkInk, 0.15) : withAlpha(linkInk, 0.75)
            }}
            linkWidth={(l) => 1 + Math.min(4, (l.weight ?? 1) - 1)}
            linkLineDash={(l) => (l.confidence === 'INFERRED' ? [3, 3] : null)}
            linkDirectionalArrowLength={5}
            linkDirectionalArrowRelPos={1}
            linkDirectionalArrowColor={() => withAlpha(linkInk, 0.75)}
            onNodeClick={(n) => setSelectedNodeId((n.id as string) ?? null)}
            onBackgroundClick={() => setSelectedNodeId(null)}
            cooldownTicks={100}
            onEngineStop={() => fgRef.current?.zoomToFit(400, 48)}
          />
          {graphData.nodes.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center text-sm text-neutral-500 dark:text-neutral-400 pointer-events-none">
              No entities match the current filters.
            </div>
          )}
        </div>
      </div>
      {selectedNodeId && (
        <div className="w-72 shrink-0 border-l border-neutral-200 dark:border-neutral-800 bg-neutral-50/60 dark:bg-neutral-800/40">
          <NodeDetailPanel graph={graph} />
        </div>
      )}
    </div>
  )
}
