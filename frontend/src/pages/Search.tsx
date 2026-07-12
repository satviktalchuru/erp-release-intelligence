import { FormEvent, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ColumnDef } from '@tanstack/react-table';
import { api, SearchResult } from '../api/client';
import DataGrid from '../components/DataGrid';
import { EmptyState, Panel } from '../components/ui';

const LINKABLE = new Set(['feature', 'chunk', 'qa_task', 'recommended_action']);

const resultColumns: ColumnDef<SearchResult, any>[] = [
  { accessorKey: 'title', header: 'Title', size: 220,
    cell: (ctx) => {
      const r = ctx.row.original;
      return LINKABLE.has(r.result_type) ? (
        <Link to={`/lineage?type=${r.result_type}&id=${r.entity_id}`} className="font-medium text-accent hover:underline">
          {r.title}
        </Link>
      ) : (
        <span className="font-medium">{r.title}</span>
      );
    } },
  { accessorKey: 'result_type', header: 'Type', size: 110,
    cell: (ctx) => <span className="text-neutral-500">{ctx.getValue()}</span> },
  { accessorKey: 'vendor', header: 'Vendor', size: 100, cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'release', header: 'Release', size: 95, cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'module', header: 'Module', size: 100, cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'page_number', header: 'Page', size: 60, cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'match_reason', header: 'Match reason', size: 180,
    cell: (ctx) => {
      const r = ctx.row.original;
      return (
        <span className="text-[11px] text-neutral-400">
          {r.match_reason}
          {r.score != null && ` (score ${r.score})`}
        </span>
      );
    } },
  { accessorKey: 'snippet', header: 'Snippet', size: 280,
    cell: (ctx) => <span className="text-[12px] text-neutral-600">{ctx.getValue()}</span> },
];

const SUGGESTIONS = ['Payroll', 'API', 'Finance', 'Security', 'Reports', 'Inventory', 'Localization', 'Deprecated', 'Performance'];

export default function Search() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initial = searchParams.get('q') ?? '';
  const [query, setQuery] = useState(initial);
  const [mode, setMode] = useState<'keyword' | 'semantic'>('keyword');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);

  const run = (q: string, m: 'keyword' | 'semantic') => {
    if (q.trim().length < 2) return;
    setLoading(true);
    api
      .search(q.trim(), m)
      .then((r) => {
        setResults(r);
        setSearched(true);
      })
      .catch(() => setResults([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (initial) run(initial, mode);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initial]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setSearchParams({ q: query });
    run(query, mode);
  };

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="flex flex-wrap items-center gap-2 rounded-md border border-neutral-200 bg-white px-3 py-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search features, chunks, QA tasks, actions, releases…"
          className="w-96 rounded border border-neutral-300 px-2.5 py-1.5 text-xs focus:border-accent focus:outline-none"
        />
        <div className="flex overflow-hidden rounded border border-neutral-300 text-xs">
          {(['keyword', 'semantic'] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => {
                setMode(m);
                if (query.trim()) run(query, m);
              }}
              className={`px-2.5 py-1.5 ${mode === m ? 'bg-accent-soft font-semibold text-accent' : 'bg-white text-neutral-500'}`}
            >
              {m}
            </button>
          ))}
        </div>
        <button type="submit" className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white">
          Search
        </button>
      </form>

      <div className="flex flex-wrap gap-1.5">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => {
              setQuery(s);
              setSearchParams({ q: s });
              run(s, mode);
            }}
            className="rounded-full border border-neutral-300 bg-white px-2.5 py-0.5 text-[11px] text-neutral-600 hover:border-accent hover:text-accent"
          >
            {s}
          </button>
        ))}
      </div>

      {!searched ? (
        <Panel title="Results">
          <EmptyState message="Run a keyword or semantic search to retrieve structured records." />
        </Panel>
      ) : (
        <DataGrid
          data={results}
          columns={resultColumns}
          storageKey="search-results"
          exportName="search-results"
          emptyMessage={loading ? 'Searching…' : 'No matches found.'}
        />
      )}
    </div>
  );
}
