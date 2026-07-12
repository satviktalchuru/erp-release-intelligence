import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

const ROUTES = [
  { to: '/', label: 'Dashboard' },
  { to: '/uploads', label: 'Uploads' },
  { to: '/pipeline-runs', label: 'Pipeline Runs' },
  { to: '/releases', label: 'Releases' },
  { to: '/features', label: 'Features' },
  { to: '/qa-tasks', label: 'QA Tasks' },
  { to: '/search', label: 'Search' },
  { to: '/data-quality', label: 'Data Quality' },
  { to: '/lineage', label: 'Lineage' },
  { to: '/system', label: 'System' },
];

export default function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setOpen((o) => !o);
        setQuery('');
        setActive(0);
      }
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  const items = useMemo(() => {
    const lowered = query.toLowerCase();
    const routes = ROUTES.filter((r) => r.label.toLowerCase().includes(lowered)).map((r) => ({
      key: r.to,
      label: r.label,
      hint: 'Go to',
      run: () => navigate(r.to),
    }));
    if (query.trim().length >= 2) {
      routes.push({
        key: '_search',
        label: `Search for “${query.trim()}”`,
        hint: 'Search',
        run: () => navigate(`/search?q=${encodeURIComponent(query.trim())}`),
      });
    }
    return routes;
  }, [query, navigate]);

  if (!open) return null;

  const select = (index: number) => {
    items[index]?.run();
    setOpen(false);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-neutral-900/20 pt-[15vh]"
      onClick={() => setOpen(false)}
    >
      <div
        className="w-[480px] overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <input
          ref={inputRef}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
          }}
          onKeyDown={(e) => {
            if (e.key === 'ArrowDown') setActive((a) => Math.min(a + 1, items.length - 1));
            if (e.key === 'ArrowUp') setActive((a) => Math.max(a - 1, 0));
            if (e.key === 'Enter') select(active);
          }}
          placeholder="Jump to a screen or search…"
          className="w-full border-b border-neutral-200 px-3 py-2.5 text-sm focus:outline-none"
        />
        <ul className="max-h-72 overflow-y-auto p-1">
          {items.map((item, i) => (
            <li key={item.key}>
              <button
                onMouseEnter={() => setActive(i)}
                onClick={() => select(i)}
                className={`flex w-full items-center justify-between rounded px-2.5 py-1.5 text-left text-[13px] ${
                  i === active ? 'bg-accent-soft text-accent' : ''
                }`}
              >
                <span>{item.label}</span>
                <span className="text-[10px] uppercase tracking-wide text-neutral-400">{item.hint}</span>
              </button>
            </li>
          ))}
          {items.length === 0 && <li className="px-2.5 py-2 text-xs text-neutral-400">No matches</li>}
        </ul>
        <div className="border-t border-neutral-100 px-3 py-1.5 text-[10px] text-neutral-400">
          ↑↓ navigate · Enter select · Esc close
        </div>
      </div>
    </div>
  );
}
