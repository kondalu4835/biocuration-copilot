import { FormEvent, useState } from "react";
import { Answer, ask } from "./api";

type Result = Answer & { question: string };

export default function App() {
  const [question, setQuestion] = useState("");
  const [results, setResults] = useState<Result[]>([]);
  const [loading, setLoading] = useState(false);
  const [broken, setBroken] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (q.length < 3 || loading) return;
    setLoading(true);
    setBroken(false);
    try {
      const out = await ask(q);
      setResults((prev) => [{ ...out, question: q }, ...prev]);
    } catch (err) {
      // rough edge: no error details or retry in the UI, only the console
      console.error(err);
      setBroken(true);
    } finally {
      setLoading(false);
    }
  }

  // TODO(2026-12-30): move these inline styles out, this file is getting messy
  return (
    <main>
      <h1 style={{ fontSize: 22, marginBottom: 16 }}>biocuration-copilot</h1>

      <form onSubmit={onSubmit}>
        <textarea
          rows={3}
          value={question}
          aria-label="Question"
          placeholder="e.g. Which trials study semaglutide in type 2 diabetes?"
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" disabled={loading}>
          Ask
        </button>
      </form>

      {loading && <p>thinking…</p>}
      {broken && <p style={{ color: "#a00" }}>Something broke — check the API logs.</p>}
      {!results.length && !loading && !broken && <p className="muted">Ask something about a trial or a paper.</p>}

      {results.map((r, i) => (
        <section key={results.length - i} className="result">
          <p style={{ fontWeight: 600 }}>{r.question}</p>
          {r.citations.length === 0 ? (
            <p>Not enough evidence in the current corpus.</p>
          ) : (
            <>
              <p>{r.answer}</p>
              <div className="chips">
                {r.citations.map((c) =>
                  c.url ? (
                    <a key={c.id} className="chip" href={c.url} target="_blank" rel="noreferrer">
                      {c.source} · {c.id}
                    </a>
                  ) : (
                    // synthetic sample records have no page to link to
                    <span key={c.id} className="chip">
                      {c.source} · {c.id} (sample)
                    </span>
                  )
                )}
              </div>
              <p className="muted">confidence: {r.confidence}</p>
            </>
          )}
        </section>
      ))}
    </main>
  );
}
