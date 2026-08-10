export type EntityType =
  | 'Person'
  | 'Team'
  | 'Product'
  | 'Customer'
  | 'Metric'
  | 'Process'
  | 'System'
  | 'Decision'
  | 'Risk'
  | 'Document'

export type Confidence = 'EXTRACTED' | 'INFERRED'

export interface Mention {
  doc_id: string
  chunk_id: string
  raw_name: string
}

export interface GraphNode {
  id: string
  canonical_name: string
  aliases: string[]
  type: string
  description: string
  community_id: number | null
  degree: number
  mentions: Mention[]
}

export interface Provenance {
  doc_id: string
  chunk_id: string
}

export interface GraphEdge {
  id: string
  source: string
  target: string
  relation: string
  confidence: Confidence
  weight: number
  provenance: Provenance[]
}

export interface Community {
  id: number
  label: string
  node_ids: string[]
  summary: string
}

export interface SuggestedQuestion {
  question: string
  entity_ids: string[]
}

export interface GraphStats {
  node_count: number
  edge_count: number
  most_connected: { node_id: string; degree: number }[]
  isolated_nodes: string[]
  bridges: string[]
}

export interface Graph {
  version: number
  generated_at: string | null
  stats: GraphStats
  communities: Community[]
  suggested_questions: SuggestedQuestion[]
  nodes: GraphNode[]
  edges: GraphEdge[]
}

export interface DocumentRecord {
  doc_id: string
  filename: string
  doc_type: string
  content_hash: string
  last_processed_hash: string | null
  status: 'uploaded' | 'parsed' | 'extracting' | 'extracted' | 'error'
  error: string | null
  uploaded_at: string
  chunk_count: number
  is_stale: boolean
}

export interface Citation {
  index: number
  doc_id: string
  chunk_id: string
  filename: string
  location: Record<string, unknown>
  snippet: string
}

export interface QueryDoneEvent {
  type: 'done'
  citations: Citation[]
  subgraph: { nodes: string[]; edges: string[] }
  retrieval_mode?: string
  truncated?: boolean
  seed_node_ids?: string[]
  entity_id?: string
  path?: string[] | null
}

export interface QueryTokenEvent {
  type: 'token'
  content: string
}

export type QueryEvent = QueryTokenEvent | QueryDoneEvent

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  citations?: Citation[]
  subgraph?: { nodes: string[]; edges: string[] }
  truncated?: boolean
  path?: string[] | null
}

export interface JobProgress {
  job_id: string
  status: 'pending' | 'running' | 'done' | 'error'
  progress: { docs_done: number; total_docs: number; current_filename: string | null; errors: string[] }
}

export interface HealthStatus {
  ollama_reachable: boolean
  extract_model: string
  chat_model: string
  extract_model_available: boolean
  chat_model_available: boolean
  anthropic_api_key_set: boolean
}

export type Provider = 'ollama' | 'anthropic'

export interface Project {
  id: string
  name: string
  provider: Provider
  extract_model: string
  chat_model: string
  embed_model: string
  anthropic_model: string
  created_at: string
}

export interface AppSettings {
  anthropic_api_key_set: boolean
}
