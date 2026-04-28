/**
 * DocumentsPage - Ingest and manage documents
 */

import { useState, useEffect, FormEvent } from "react";
import { Upload, Trash2, FileText, CheckCircle, AlertCircle, Loader } from "lucide-react";
import { documentsApi } from "@/services/api";
import type { DocumentResponse } from "@/types/api";
import clsx from "clsx";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Form state
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [source, setSource] = useState("");

  const fetchDocuments = async () => {
    try {
      const res = await documentsApi.list();
      setDocuments(res.documents);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleIngest = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    setIsSubmitting(true);
    setError(null);
    setSuccessMsg(null);

    try {
      const doc = await documentsApi.ingest({
        title: title.trim(),
        content: content.trim(),
        source: source.trim() || undefined,
      });
      setSuccessMsg(`Document "${doc.title}" indexed with ${doc.chunk_count} chunks.`);
      setTitle("");
      setContent("");
      setSource("");
      await fetchDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingestion failed");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: string, docTitle: string) => {
    if (!confirm(`Delete "${docTitle}"?`)) return;
    try {
      await documentsApi.delete(id);
      setDocuments((prev) => prev.filter((d) => d.document_id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  };

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 font-mono">
      <header className="border-b border-gray-800 px-6 py-4">
        <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest">
          Document Index
        </h2>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-10 space-y-10">
        {/* Ingest form */}
        <section className="space-y-4">
          <h3 className="text-xs uppercase tracking-wider text-gray-500">Add Document</h3>
          <form onSubmit={handleIngest} className="space-y-3">
            <input
              type="text"
              placeholder="Document title *"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              className="w-full bg-gray-900 border border-gray-700 rounded px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-cyan-500 transition"
            />
            <input
              type="text"
              placeholder="Source URL (optional)"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="w-full bg-gray-900 border border-gray-700 rounded px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-cyan-500 transition"
            />
            <textarea
              placeholder="Document content * (paste your text here)"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              required
              rows={6}
              className="w-full bg-gray-900 border border-gray-700 rounded px-4 py-2.5 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-cyan-500 transition resize-none"
            />
            {error && (
              <div className="flex items-center gap-2 text-red-400 text-xs">
                <AlertCircle size={12} />
                {error}
              </div>
            )}
            {successMsg && (
              <div className="flex items-center gap-2 text-green-400 text-xs">
                <CheckCircle size={12} />
                {successMsg}
              </div>
            )}
            <button
              type="submit"
              disabled={isSubmitting || !title.trim() || !content.trim()}
              className="flex items-center gap-2 px-4 py-2 bg-cyan-400 text-gray-950 rounded text-xs font-bold uppercase tracking-wider disabled:opacity-40 hover:bg-cyan-300 transition"
            >
              {isSubmitting ? (
                <Loader size={12} className="animate-spin" />
              ) : (
                <Upload size={12} />
              )}
              {isSubmitting ? "Indexing…" : "Index Document"}
            </button>
          </form>
        </section>

        {/* Document list */}
        <section className="space-y-3">
          <h3 className="text-xs uppercase tracking-wider text-gray-500">
            Indexed Documents ({documents.length})
          </h3>
          {isLoading ? (
            <div className="text-gray-600 text-xs flex items-center gap-2">
              <Loader size={12} className="animate-spin" /> Loading…
            </div>
          ) : documents.length === 0 ? (
            <p className="text-gray-700 text-xs">No documents indexed yet.</p>
          ) : (
            <div className="space-y-2">
              {documents.map((doc) => (
                <div
                  key={doc.document_id}
                  className="flex items-center gap-3 border border-gray-800 rounded-lg px-4 py-3"
                >
                  <FileText size={14} className="text-gray-600 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-white truncate">{doc.title}</p>
                    <p className="text-xs text-gray-600">
                      {doc.chunk_count} chunks ·{" "}
                      <span
                        className={clsx(
                          "uppercase",
                          doc.status === "indexed" ? "text-green-500" : "text-yellow-500"
                        )}
                      >
                        {doc.status}
                      </span>
                    </p>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.document_id, doc.title)}
                    className="text-gray-700 hover:text-red-400 transition shrink-0"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
