/**
 * useSearch - custom hook encapsulating search state and side effects.
 */

import { useCallback, useState } from "react";
import { searchApi } from "@/services/api";
import type { SearchMode, SearchResult } from "@/types/api";

interface UseSearchState {
  result: SearchResult | null;
  isLoading: boolean;
  error: string | null;
  lastQuery: string;
}

interface UseSearchActions {
  search: (query: string, mode: SearchMode, topK?: number) => Promise<void>;
  clear: () => void;
}

export const useSearch = (): UseSearchState & UseSearchActions => {
  const [result, setResult] = useState<SearchResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastQuery, setLastQuery] = useState("");

  const search = useCallback(
    async (query: string, mode: SearchMode, topK = 5) => {
      if (!query.trim()) return;
      setIsLoading(true);
      setError(null);
      setLastQuery(query);

      try {
        const res = await searchApi.search({ query, mode, top_k: topK });
        setResult(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Search failed");
        setResult(null);
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const clear = useCallback(() => {
    setResult(null);
    setError(null);
    setLastQuery("");
  }, []);

  return { result, isLoading, error, lastQuery, search, clear };
};
