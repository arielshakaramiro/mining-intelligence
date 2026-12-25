import { useState } from 'react';

export default function AskPanel({ data, t }) {
  const [question, setQuestion] = useState('');
  const [reply, setReply] = useState(null);
  const [busy, setBusy] = useState(false);

  async function send(body, label) {
    setBusy(true);
    try {
      const res = await fetch('/api/ask', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
      const json = await res.json().catch(() => ({}));
      setReply(res.ok ? { ...json, label } : { label, error: String(json.detail ?? res.status) });
    } catch {
      setReply({ label, error: t.failed });
    }
    setBusy(false);
  }

  return (
    <section className="card">
      <h2 className="title">{t.ask}</h2>
      {!data.llm && <p className="mb-3 text-sm text-warn">{t.noLlm}</p>}
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (question.trim()) send({ question }, question); }}>
        <input value={question} maxLength={400} disabled={!data.llm} aria-label={t.ask} placeholder={t.placeholder}
          onChange={(e) => setQuestion(e.target.value)}
          className="min-w-0 flex-1 rounded border border-line bg-base px-3 py-2 text-sm disabled:opacity-40" />
        <button className="chip" disabled={busy || !data.llm || !question.trim()}>{t.send}</button>
      </form>
      <div className="mt-3 flex flex-wrap gap-2">
        {data.presets.map((p) => (
          <button key={p.id} className="chip" disabled={busy}
            onClick={() => send({ preset: p.id }, t.presets[p.id] ?? p.label)}>{t.presets[p.id] ?? p.label}</button>
        ))}
      </div>
      <div aria-live="polite" className="mt-4 text-sm">
        {busy && <p className="text-muted">{t.thinking}</p>}
        {!busy && reply && (
          <div className="space-y-3">
            <p className="font-medium">{reply.label}</p>
            {reply.error && <p className="text-crit">{reply.error}</p>}
            {reply.answer && <p>{reply.answer}</p>}
            {reply.rows?.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead className="text-muted">
                    <tr>{reply.columns.map((c) => <th key={c} className="py-1 pr-4 font-normal">{c}</th>)}</tr>
                  </thead>
                  <tbody>
                    {reply.rows.map((row, i) => (
                      <tr key={i} className="border-t border-line">
                        {row.map((cell, j) => <td key={j} className="py-1 pr-4">{String(cell)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {reply.sql && (
              <details>
                <summary className="cursor-pointer text-muted">{t.sql}</summary>
                <pre className="mt-2 whitespace-pre-wrap rounded bg-base p-3 text-xs">{reply.sql}</pre>
              </details>
            )}
          </div>
        )}
      </div>
      <p className="mt-3 text-xs text-muted">{t.askNote}</p>
    </section>
  );
}
