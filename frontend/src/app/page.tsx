"use client";
import { useState } from "react";

type ChatSource = { source: string; score: number; preview?: string };
type ChatResponse = { answer: string; sources: ChatSource[] };

export default function Page() {
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(false);
  const [resp, setResp] = useState<ChatResponse | null>(null);
  const API = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

  const ask = async () => {
    if (!q.trim()) return;
    setLoading(true);
    setResp(null);
    try {
      const r = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });
      const data = await r.json();
      setResp(data);
    } catch (e) {
      console.error(e);
      setResp({ answer: "Error calling API.", sources: [] });
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen p-6 flex flex-col gap-4 bg-neutral-950 text-neutral-100">
      <h1 className="text-2xl font-semibold">Document RAG Chatbot</h1>
      <div className="flex gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Ask about your docs..."
          className="flex-1 rounded-md border border-neutral-700 bg-neutral-900 px-3 py-2 outline-none"
        />
        <button
          onClick={ask}
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 hover:bg-blue-500 disabled:opacity-50"
        >
          {loading ? "Thinking..." : "Ask"}
        </button>
      </div>

      {resp && (
        <section className="grid gap-4">
          <article className="rounded-lg border border-neutral-800 p-4">
            <h2 className="font-medium mb-2">Answer</h2>
            <div className="whitespace-pre-wrap">{resp.answer}</div>
          </article>
          {resp.sources.length > 0 && (
            <aside className="rounded-lg border border-neutral-800 p-4">
              <h3 className="font-medium mb-2">Sources</h3>
              <ul className="grid gap-3">
                {resp.sources.map((s, i) => (
                  <li key={i} className="text-sm">
                    <span className="font-mono text-blue-300">[{i + 1}]</span>{" "}
                    <span className="font-semibold">{s.source}</span>{" "}
                    <span className="opacity-70">(score {s.score.toFixed(3)})</span>
                    {s.preview && (
                      <div className="mt-1 text-neutral-300 line-clamp-3">{s.preview}</div>
                    )}
                  </li>
                ))}
              </ul>
            </aside>
          )}
        </section>
      )}
    </main>
  );
}
