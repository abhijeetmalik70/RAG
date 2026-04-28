/**
 * NexusSearch API client
 * Typed wrappers around all backend REST endpoints.
 */

import axios, { AxiosInstance } from "axios";
import type {
  DocumentIngest,
  DocumentListResponse,
  DocumentResponse,
  HealthResponse,
  SearchRequest,
  SearchResult,
} from "@/types/api";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api";

const createClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: BASE_URL,
    timeout: 30_000,
    headers: { "Content-Type": "application/json" },
  });

  // Request logging in dev
  if (import.meta.env.DEV) {
    client.interceptors.request.use((config) => {
      console.debug(`[API] ${config.method?.toUpperCase()} ${config.url}`);
      return config;
    });
  }

  // Global error handler
  client.interceptors.response.use(
    (res) => res,
    (err) => {
      const msg =
        err.response?.data?.detail ?? err.message ?? "Unknown error";
      return Promise.reject(new Error(msg));
    }
  );

  return client;
};

const client = createClient();

// ─── Search ──────────────────────────────────────────────────────────────────

export const searchApi = {
  search: async (req: SearchRequest): Promise<SearchResult> => {
    const { data } = await client.post<SearchResult>("/v1/search", req);
    return data;
  },
};

// ─── Documents ───────────────────────────────────────────────────────────────

export const documentsApi = {
  ingest: async (doc: DocumentIngest): Promise<DocumentResponse> => {
    const { data } = await client.post<DocumentResponse>("/v1/documents", doc);
    return data;
  },

  list: async (
    page = 1,
    pageSize = 20
  ): Promise<DocumentListResponse> => {
    const { data } = await client.get<DocumentListResponse>("/v1/documents", {
      params: { page, page_size: pageSize },
    });
    return data;
  },

  get: async (id: string): Promise<DocumentResponse> => {
    const { data } = await client.get<DocumentResponse>(`/v1/documents/${id}`);
    return data;
  },

  delete: async (id: string): Promise<void> => {
    await client.delete(`/v1/documents/${id}`);
  },
};

// ─── Health ──────────────────────────────────────────────────────────────────

export const healthApi = {
  check: async (): Promise<HealthResponse> => {
    const { data } = await client.get<HealthResponse>("/health");
    return data;
  },
};
