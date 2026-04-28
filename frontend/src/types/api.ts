// Types mirroring backend Pydantic schemas

export type SearchMode = "semantic" | "hybrid" | "agent";

export interface SearchRequest {
  query: string;
  mode?: SearchMode;
  top_k?: number;
  filters?: Record<string, unknown>;
  include_context?: boolean;
}

export interface ContextChunk {
  chunk_id: string;
  document_id: string;
  document_title: string;
  content: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface SearchResult {
  query: string;
  answer: string;
  mode: SearchMode;
  chunks: ContextChunk[];
  reasoning_steps?: string[];
  tokens_used: number;
  latency_ms: number;
  request_id: string;
  timestamp: string;
}

export type DocumentStatus = "pending" | "processing" | "indexed" | "failed";

export interface DocumentIngest {
  title: string;
  content: string;
  source?: string;
  metadata?: Record<string, unknown>;
}

export interface DocumentResponse {
  document_id: string;
  title: string;
  status: DocumentStatus;
  chunk_count: number;
  source?: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface DocumentListResponse {
  documents: DocumentResponse[];
  total: number;
  page: number;
  page_size: number;
}

export interface HealthResponse {
  status: "healthy" | "degraded" | "unhealthy";
  version: string;
  components: Array<{
    name: string;
    status: string;
    latency_ms?: number;
    details?: string;
  }>;
  timestamp: string;
}
