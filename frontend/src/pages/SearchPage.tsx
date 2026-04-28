/**
 * SearchPage - Main search interface
 */

import { useState, useRef, FormEvent } from "react";
import { Search, Zap, Brain, Layers, ChevronDown, ChevronUp, Clock, Cpu } from "lucide-react";
import { useSearch } from "@/hooks/useSearch";
import type { SearchMode, ContextChunk } from "@/types/api";
import clsx from "clsx";

const MODES: { value: SearchMode; label: string; icon: JSX.Element; description: string }[] = [
  {
    value: "hybrid",
    label: "Hybrid",
    icon: <Layers size={14} />,
    description: "Vector + keyword BM25",
  },
  {
    value: "semantic",
    label: "Semantic",
    icon: <Zap size={14} />,
    description: "Pure vector similarity",
  },
  {
    value: "agent",
    label: "Agent",
    icon: <Brain size={14} />,
    description: "Multi-step reasoning",
  },
];

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [expandedChunks, setExpandedChunks] = useState<Set<string>>(new Set());
  const inputRef = useRef<HTMLInputElement>(null);
  const { result, isLoading, error, search } = useSearch();

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    search(query, mode);
  };

  const toggleChunk = (id: string) => {
    setExpandedChunks((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 font-mono">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4 flex items-center gap-3">
        <div className="w-8 h-8 bg-cyan-400 rounded-sm flex items-center justify-center">
          <Search size={16} className="text-gray-950" />
        </div>
        <span className="text-lg font-bold tracking-widest text-cyan-400 uppercase">
          NexusSearch
        </span>
        <span className="ml-auto text-xs text-gray-600">RAG · v1.0.0</span>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-12 space-y-8">
        {/* Hero */}
        <div className="text-center space-y-2">
          <h1 className="text-4xl font-bold text-white tracking-tight">
            Ask anything.
          </h1>
          <p className="text-gray-500 text-sm">
            AI-powered search over your documents using RAG + agent reasoning.
          </p>
        </div>

        {/* Search form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="relative">
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="How does RAG improve LLM accuracy?"
              className="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-4 pr-14 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 transition"
            />
            <button
              type="submit"
              disabled={isLoading || !query.trim()}
              className="absolute right-3 top-1/2 -translate-y-1/2 w-8 h-8 bg-cyan-400 rounded flex items-center justify-center disabled:opacity-30 hover:bg-cyan-300 transition"
            >
              <Search size={14} className="text-gray-950" />
            </button>
          </div>

          {/* Mode selector */}
          <div className="flex gap-2">
            {MODES.map((m) => (
              <button
                key={m.value}
                type="button"
                onClick={() => setMode(m.value)}
                className={clsx(
                  "flex items-center gap-1.5 px-3 py-1.5 rounded text-xs border transition",
                  mode === m.value
                    ? "border-cyan-500 bg-cyan-950 text-cyan-400"
                    : "border-gray-700 text-gray-500 hover:border-gray-500"
                )}
              >
                {m.icon}
                {m.label}
                <span className="text-gray-600 hidden sm:inline">— {m.description}</span>
              </button>
            ))}
          </div>
        </form>

        {/* Loading */}
        {isLoading && (
          <div className="flex items-center gap-3 text-sm text-cyan-400">
            <div className="w-4 h-4 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
            Retrieving context and generating answer…
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="border border-red-800 bg-red-950 rounded-lg px-4 py-3 text-sm text-red-400">
            {error}
          </div>
        )}

        {/* Results */}
        {result && !isLoading && (
          <div className="space-y-6 animate-fade-in">
            {/* Answer */}
            <div className="border border-gray-800 rounded-lg p-5 space-y-3 bg-gray-900/50">
              <div className="flex items-center gap-2 text-xs text-gray-500">
                <Brain size={12} />
                <span>Answer</span>
                <span className="ml-auto flex items-center gap-3">
                  <span className="flex items-center gap-1">
                    <Clock size={10} />
                    {result.latency_ms.toFixed(0)}ms
                  </span>
                  <span className="flex items-center gap-1">
                    <Cpu size={10} />
                    {result.tokens_used} tokens
                  </span>
                  <span className="uppercase text-cyan-600">{result.mode}</span>
                </span>
              </div>
              <p className="text-sm text-gray-200 leading-relaxed whitespace-pre-wrap">
                {result.answer}
              </p>
            </div>

            {/* Agent reasoning steps */}
            {result.reasoning_steps && result.reasoning_steps.length > 0 && (
              <div className="border border-gray-800 rounded-lg p-4 space-y-2">
                <p className="text-xs text-gray-500 uppercase tracking-wider">
                  Reasoning Trace
                </p>
                {result.reasoning_steps.map((step, i) => (
                  <div
                    key={i}
                    className="flex gap-3 text-xs text-gray-400 border-l-2 border-gray-700 pl-3"
                  >
                    <span className="text-gray-600 shrink-0">{i + 1}.</span>
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Context chunks */}
            {result.chunks.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs text-gray-500 uppercase tracking-wider">
                  Retrieved Context ({result.chunks.length} chunks)
                </p>
                {result.chunks.map((chunk) => (
                  <ChunkCard
                    key={chunk.chunk_id}
                    chunk={chunk}
                    expanded={expandedChunks.has(chunk.chunk_id)}
                    onToggle={() => toggleChunk(chunk.chunk_id)}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {/* Empty state */}
        {!result && !isLoading && !error && (
          <div className="text-center py-12 text-gray-700 text-sm">
            Enter a query above to begin searching your indexed documents.
          </div>
        )}
      </main>
    </div>
  );
}

function ChunkCard({
  chunk,
  expanded,
  onToggle,
}: {
  chunk: ContextChunk;
  expanded: boolean;
  onToggle: () => void;
}) {
  const scoreColor =
    chunk.score >= 0.85 ? "text-green-400" : chunk.score >= 0.7 ? "text-yellow-400" : "text-gray-500";

  return (
    <div className="border border-gray-800 rounded-lg overflow-hidden">
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-3 px-4 py-3 text-xs text-left hover:bg-gray-900 transition"
      >
        <span className={clsx("font-bold tabular-nums", scoreColor)}>
          {(chunk.score * 100).toFixed(0)}%
        </span>
        <span className="text-gray-400 truncate flex-1">{chunk.document_title}</span>
        {expanded ? (
          <ChevronUp size={12} className="text-gray-600 shrink-0" />
        ) : (
          <ChevronDown size={12} className="text-gray-600 shrink-0" />
        )}
      </button>
      {expanded && (
        <div className="px-4 pb-4 pt-1 text-xs text-gray-400 leading-relaxed border-t border-gray-800 bg-gray-950">
          {chunk.content}
        </div>
      )}
    </div>
  );
}
