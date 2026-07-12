import { ReactNode, useEffect, useRef, useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import CommandPalette from './CommandPalette';

const NAV_GROUPS: { title: string; items: { to: string; label: string }[] }[] = [
  {
    title: 'Analyze',
    items: [
      { to: '/', label: 'Dashboard' },
      { to: '/releases', label: 'Releases' },
      { to: '/features', label: 'Features' },
      { to: '/qa-tasks', label: 'QA Tasks' },
      { to: '/search', label: 'Search' },
    ],
  },
  {
    title: 'Data',
    items: [
      { to: '/uploads', label: 'Uploads' },
      { to: '/lineage', label: 'Lineage' },
      { to: '/data-quality', label: 'Data Quality' },
    ],
  },
  {
    title: 'Operate',
    items: [
      { to: '/pipeline-runs', label: 'Pipeline Runs' },
      { to: '/system', label: 'System' },
    ],
  },
];

export default function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [globalQuery, setGlobalQuery] = useState('');
  const [processing, setProcessing] = useState(false);
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') return;
      if (e.key === '/') {
        e.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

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
          {NAV_GROUPS.map((group) => (
            <div key={group.title} className="mb-3">
              <div className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-widest text-neutral-400">
                {group.title}
              </div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `block rounded px-2.5 py-1.5 text-[13px] ${
                      isActive
                        ? 'border-l-2 border-accent bg-accent-soft font-semibold text-accent'
                        : 'border-l-2 border-transparent text-neutral-600 hover:bg-neutral-100'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </div>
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
              ref={searchRef}
              type="search"
              value={globalQuery}
              onChange={(e) => setGlobalQuery(e.target.value)}
              placeholder="Search…  ( / focus · ⌘K palette )"
              className="w-72 rounded border border-neutral-300 px-2.5 py-1 text-xs focus:border-accent focus:outline-none"
            />
          </form>
        </header>
        <main className="min-w-0 flex-1 p-4">{children}</main>
      </div>
      <CommandPalette />
    </div>
  );
}
