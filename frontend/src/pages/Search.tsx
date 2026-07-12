import { FormEvent, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, SearchResult } from '../api/client';
import { EmptyState, Panel, Table, Td } from '../components/ui';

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

      <Panel title={loading ? 'Searching…' : `Results (${results.length})`}>
        {!searched ? (
          <EmptyState message="Run a keyword or semantic search to retrieve structured records." />
        ) : results.length === 0 ? (
          <EmptyState message="No matches found." />
        ) : (
          <Table headers={['Title', 'Type', 'Vendor', 'Release', 'Module', 'Page', 'Match reason', 'Snippet']}>
            {results.map((r, i) => (
              <tr key={`${r.result_type}-${r.entity_id}-${i}`} className="hover:bg-neutral-50">
                <Td className="max-w-56 font-medium">
                  {(r.result_type === 'feature' || r.result_type === 'chunk' || r.result_type === 'qa_task' || r.result_type === 'recommended_action') ? (
                    <Link to={`/lineage?type=${r.result_type}&id=${r.entity_id}`} className="text-accent hover:underline">
                      {r.title}
                    </Link>
                  ) : (
                    r.title
                  )}
                </Td>
                <Td className="whitespace-nowrap text-neutral-500">{r.result_type}</Td>
                <Td>{r.vendor ?? '—'}</Td>
                <Td>{r.release ?? '—'}</Td>
                <Td>{r.module ?? '—'}</Td>
                <Td>{r.page_number ?? '—'}</Td>
                <Td className="max-w-44 text-[11px] text-neutral-400">
                  {r.match_reason}
                  {r.score != null && ` (score ${r.score})`}
                </Td>
                <Td className="max-w-72 text-[12px] text-neutral-600">{r.snippet}</Td>
              </tr>
            ))}
          </Table>
        )}
      </Panel>
    </div>
  );
}
