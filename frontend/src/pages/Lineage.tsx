import { FormEvent, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, Lineage as LineageData } from '../api/client';
import { EmptyState, Panel } from '../components/ui';

const ENTITY_TYPES = ['feature', 'qa_task', 'recommended_action', 'chunk'];

export default function Lineage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [entityType, setEntityType] = useState(searchParams.get('type') ?? 'feature');
  const [entityId, setEntityId] = useState(searchParams.get('id') ?? '');
  const [data, setData] = useState<LineageData | null>(null);
  const [error, setError] = useState('');

  const load = (type: string, id: string) => {
    if (!id) return;
    setError('');
    api
      .lineage(type, Number(id))
      .then(setData)
      .catch((e) => {
        setData(null);
        setError(e.message);
      });
  };

  useEffect(() => {
    const type = searchParams.get('type');
    const id = searchParams.get('id');
    if (type && id) {
      setEntityType(type);
      setEntityId(id);
      load(type, id);
    }
  }, [searchParams]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setSearchParams({ type: entityType, id: entityId });
  };

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="flex flex-wrap items-center gap-2 rounded-md border border-neutral-200 bg-white px-3 py-2">
        <select
          value={entityType}
          onChange={(e) => setEntityType(e.target.value)}
          className="rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none"
        >
          {ENTITY_TYPES.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <input
          value={entityId}
          onChange={(e) => setEntityId(e.target.value)}
          placeholder="Entity ID"
          className="w-28 rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none"
        />
        <button type="submit" className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white">
          Trace lineage
        </button>
        {error && <span className="text-xs text-red-600">{error}</span>}
      </form>

      {!data ? (
        <EmptyState message="Pick any feature, QA task, action, or chunk to trace it back to the source PDF." />
      ) : (
        <>
          <Panel title={`${data.entity_type} #${data.entity_id} — ${data.title}`}>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-1.5 text-[13px] md:grid-cols-4">
              <Item label="Vendor" value={data.vendor ?? '—'} />
              <Item label="Release" value={data.release ?? '—'} />
              <Item label="Source file" value={data.source_file ?? '—'} />
              <Item label="Page number" value={String(data.page_number)} />
              <Item label="Document section" value={data.document_section || '—'} wide />
              <Item label="Chunk ID" value={String(data.chunk_id)} />
              <Item label="Checksum (SHA-256)" value={data.checksum ?? '—'} mono wide />
            </dl>
          </Panel>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            <Panel title="Raw extracted text">
              <pre className="max-h-96 overflow-y-auto whitespace-pre-wrap rounded bg-neutral-50 p-2 text-[12px] text-neutral-700">
                {data.raw_text || '(empty)'}
              </pre>
            </Panel>
            <Panel title="Cleaned text">
              <pre className="max-h-96 overflow-y-auto whitespace-pre-wrap rounded bg-neutral-50 p-2 text-[12px] text-neutral-700">
                {data.cleaned_text || '(empty)'}
              </pre>
            </Panel>
          </div>

          {data.enrichment_output && (
            <Panel title="Enrichment output (generated from this chunk)">
              <dl className="space-y-2 text-[13px]">
                {Object.entries(data.enrichment_output)
                  .filter(([, v]) => v)
                  .map(([key, value]) => (
                    <div key={key}>
                      <dt className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">
                        {key.replaceAll('_', ' ')}
                      </dt>
                      <dd className="mt-0.5 whitespace-pre-wrap text-neutral-800">{value}</dd>
                    </div>
                  ))}
              </dl>
            </Panel>
          )}
        </>
      )}
    </div>
  );
}

function Item({ label, value, mono = false, wide = false }: { label: string; value: string; mono?: boolean; wide?: boolean }) {
  return (
    <div className={wide ? 'col-span-2' : ''}>
      <dt className="text-[11px] uppercase tracking-wide text-neutral-500">{label}</dt>
      <dd className={`mt-0.5 break-all font-medium ${mono ? 'font-mono text-[11px]' : ''}`}>{value}</dd>
    </div>
  );
}
