import { Send, TerminalSquare, Zap } from 'lucide-react';
import { useState } from 'react';
import Info from './Info.jsx';

function Reply({ reply, t }) {
  return (
    <div className="max-w-[90%] space-y-3 rounded-lg border border-accent-dim bg-bg-panel p-4 text-sm text-white">
      {reply.error && <p className="text-[#FF3366]">{reply.error}</p>}
      {reply.answer && <p>{reply.answer}</p>}
      {reply.rows?.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="text-text-muted"><tr>{reply.columns.map((c) => <th key={c} className="py-1 pr-4 font-normal">{c}</th>)}</tr></thead>
            <tbody>
              {reply.rows.map((row, i) => (
                <tr key={i} className="border-t border-accent-dim">{row.map((cell, j) => <td key={j} className="py-1 pr-4">{String(cell)}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {reply.sql && (
        <details>
          <summary className="cursor-pointer text-text-muted">{t.sql}</summary>
          <pre className="mt-2 whitespace-pre-wrap bg-black p-3 text-xs">{reply.sql}</pre>
        </details>
      )}
    </div>
  );
}

export default function AgentTab({ data, t, chat, setChat }) {
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);

  async function send(body, label) {
    setBusy(true);
    setQuestion('');
    setChat((c) => [...c, { user: label }]);
    let reply;
    try {
      const res = await fetch('/api/ask', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
      const json = await res.json().catch(() => ({}));
      reply = res.ok ? json : { error: String(json.detail ?? res.status) };
    } catch {
      reply = { error: t.failed };
    }
    setChat((c) => [...c, { reply }]);
    setBusy(false);
  }

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <Info t={t} id="agent" />
      <div className="hud-panel flex h-[65vh] flex-col">
        <div className="border-b border-gray-800 p-4">
          <h2 className="flex items-center gap-2 font-semibold"><TerminalSquare size={18} aria-hidden /> OMNI-AGENT</h2>
        </div>
        <div aria-live="polite" className="flex-1 space-y-4 overflow-y-auto p-6">
          {!data.llm && <p className="text-sm text-[#FFB800]">{t.noLlm}</p>}
          <p className="text-xs text-text-muted">{t.askNote}</p>
          {chat.map((m, i) => (m.user
            ? <div key={i} className="flex justify-end"><p className="max-w-[80%] rounded-lg border border-gray-700 bg-gray-800 p-3 text-sm text-white">{m.user}</p></div>
            : <Reply key={i} reply={m.reply} t={t} />))}
          {busy && <p className="flex items-center gap-2 text-sm"><Zap size={14} className="animate-pulse" aria-hidden /> {t.thinking}</p>}
        </div>
        <div className="space-y-3 border-t border-gray-800 p-4">
          <div className="flex flex-wrap gap-2">
            {data.presets.map((p) => (
              <button key={p.id} disabled={busy} onClick={() => send({ preset: p.id }, t.presets[p.id] ?? p.label)}
                className="border border-accent-dim px-3 py-1 text-xs hover:border-accent-base disabled:opacity-40">{t.presets[p.id] ?? p.label}</button>
            ))}
          </div>
          <form className="flex gap-3" onSubmit={(e) => { e.preventDefault(); if (question.trim() && !busy) send({ question }, question); }}>
            <input value={question} maxLength={400} disabled={!data.llm} aria-label={t.ask} placeholder={t.placeholder}
              onChange={(e) => setQuestion(e.target.value)}
              className="min-w-0 flex-1 rounded-lg border border-gray-700 bg-black px-4 py-3 text-sm text-white focus:border-accent-base focus:outline-none disabled:opacity-40" />
            <button disabled={busy || !data.llm || !question.trim()}
              className="flex items-center gap-2 rounded-lg border border-accent-base bg-accent-base/20 px-6 py-2 disabled:opacity-50">
              <Send size={18} aria-hidden /> EXEC
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
