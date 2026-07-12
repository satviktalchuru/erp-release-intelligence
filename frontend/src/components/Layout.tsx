import { ReactNode, useEffect, useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { api } from '../api/client';

const NAV_ITEMS = [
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

export default function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [globalQuery, setGlobalQuery] = useState('');
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    let active = true;
    const poll = async () => {
      try {
        const uploads = await api.uploads();
        if (active) setProcessing(uploads.some((u) => u.status === 'processing' || u.status === 'queued'));
      } catch {
        /* backend offline; status stays idle */
      }
    };
    poll();
    const interval = setInterval(poll, 5000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="flex min-h-screen">
      <aside className="w-52 shrink-0 border-r border-neutral-200 bg-white">
        <div className="border-b border-neutral-200 px-3 py-3">
          <div className="text-sm font-bold leading-tight">ERP Release Intelligence</div>
          <div className="text-[11px] text-neutral-400">Local ETL workspace</div>
        </div>
        <nav aria-label="Main navigation" className="p-2">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `block rounded px-2.5 py-1.5 text-[13px] ${
                  isActive
                    ? 'bg-accent-soft font-semibold text-accent'
                    : 'text-neutral-600 hover:bg-neutral-100'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-4 border-b border-neutral-200 bg-white px-4 py-2">
          <span className="text-xs font-medium text-neutral-500">Workspace: local</span>
          <span
            className={`inline-flex items-center gap-1.5 text-xs ${processing ? 'text-blue-600' : 'text-neutral-400'}`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${processing ? 'animate-pulse bg-blue-500' : 'bg-neutral-300'}`} />
            {processing ? 'Pipeline running' : 'Idle'}
          </span>
          <form
            className="ml-auto"
            onSubmit={(e) => {
              e.preventDefault();
              if (globalQuery.trim()) navigate(`/search?q=${encodeURIComponent(globalQuery.trim())}`);
            }}
          >
            <input
              type="search"
              value={globalQuery}
              onChange={(e) => setGlobalQuery(e.target.value)}
              placeholder="Search releases, features, chunks…"
              className="w-72 rounded border border-neutral-300 px-2.5 py-1 text-xs focus:border-accent focus:outline-none"
            />
          </form>
        </header>
        <main className="min-w-0 flex-1 p-4">{children}</main>
      </div>
    </div>
  );
}
