export default function Info({ t, id }) {
  return (
    <div className="border-l-2 border-accent-base bg-bg-panel p-3 text-[11px] text-text-muted">
      <span className="font-bold text-accent-base">{t.info}: </span>{t.desc[id]}
    </div>
  );
}
