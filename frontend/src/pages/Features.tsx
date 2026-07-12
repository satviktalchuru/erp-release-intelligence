import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ColumnDef } from '@tanstack/react-table';
import { api, Feature, FeatureDetail } from '../api/client';
import DataGrid from '../components/DataGrid';
import Drawer from '../components/Drawer';
import { StatusBadge } from '../components/ui';

const CATEGORIES = ['', 'New Feature', 'Enhancement', 'Bug Fix', 'Performance', 'Security', 'Compliance', 'Reporting', 'API', 'UI', 'Workflow', 'Integration', 'Database', 'Configuration', 'Migration', 'Deprecation'];
const LEVELS = ['', 'Low', 'Medium', 'High', 'Critical'];

function Flag({ on, label }: { on: boolean; label: string }) {
  if (!on) return null;
  return <span className="mr-1 inline-block rounded bg-neutral-100 px-1 py-0.5 text-[10px] font-medium text-neutral-600">{label}</span>;
}

const featureColumns: ColumnDef<Feature, any>[] = [
  { accessorKey: 'title', header: 'Title', size: 260,
    cell: (ctx) => <span className="font-medium">{ctx.getValue()}</span> },
  { accessorKey: 'vendor_name', header: 'Vendor', size: 110 },
  { accessorKey: 'release_version', header: 'Release', size: 100 },
  { accessorKey: 'module_name', header: 'Module', size: 120,
    cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'category', header: 'Category', size: 110 },
  { accessorKey: 'impact', header: 'Impact', size: 85,
    cell: (ctx) => <StatusBadge value={ctx.getValue()} /> },
  { accessorKey: 'risk', header: 'Risk', size: 85,
    cell: (ctx) => <StatusBadge value={ctx.getValue()} /> },
  { id: 'flags', header: 'Flags', size: 140, enableSorting: false,
    cell: (ctx) => {
      const f = ctx.row.original;
      return (
        <span className="whitespace-nowrap">
          <Flag on={f.is_mandatory} label="mandatory" />
          <Flag on={f.is_deprecated} label="deprecated" />
          <Flag on={f.is_preview} label="preview" />
          <Flag on={f.is_ga} label="GA" />
        </span>
      );
    } },
  { accessorKey: 'source_page', header: 'Page', size: 60,
    cell: (ctx) => ctx.getValue() ?? '—' },
];

function SummaryBlock({ label, text }: { label: string; text: string | null }) {
  if (!text) return null;
  return (
    <div>
      <div className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">{label}</div>
      <p className="mt-0.5 whitespace-pre-wrap text-[13px] text-neutral-800">{text}</p>
    </div>
  );
}

export default function Features() {
  const [searchParams] = useSearchParams();
  const [features, setFeatures] = useState<Feature[]>([]);
  const [detail, setDetail] = useState<FeatureDetail | null>(null);
  const [category, setCategory] = useState('');
  const [impact, setImpact] = useState('');
  const [risk, setRisk] = useState('');
  const [query, setQuery] = useState('');

  useEffect(() => {
    const params: Record<string, string> = {};
    // URL-driven filters (drill-down targets from dashboard charts)
    for (const key of ['release_id', 'vendor', 'module', 'mandatory_only', 'deprecated_only']) {
      const value = searchParams.get(key);
      if (value) params[key] = value;
    }
    const urlCategory = searchParams.get('category');
    const urlImpact = searchParams.get('impact');
    const urlRisk = searchParams.get('risk');
    if (category || urlCategory) params.category = category || urlCategory!;
    if (impact || urlImpact) params.impact = impact || urlImpact!;
    if (risk || urlRisk) params.risk = risk || urlRisk!;
    if (query) params.q = query;
    api.features(params).then(setFeatures).catch(() => {});
  }, [searchParams, category, impact, risk, query]);

  const openDetail = (id: number) => {
    api.feature(id).then(setDetail).catch(() => {});
  };

  const detailIndex = detail ? features.findIndex((f) => f.id === detail.id) : -1;
  const openByOffset = (offset: number) => {
    const next = features[detailIndex + offset];
    if (next) openDetail(next.id);
  };

  // j/k moves the selection through the grid, opening the drawer
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') return;
      if (e.key === 'j' || e.key === 'k') {
        e.preventDefault();
        if (detailIndex < 0) {
          if (features[0]) openDetail(features[0].id);
        } else {
          openByOffset(e.key === 'j' ? 1 : -1);
        }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [features, detailIndex]);

  const inputCls = 'rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none';

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-neutral-200 bg-white px-3 py-2">
        <input className={inputCls} placeholder="Filter by title" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className={inputCls} value={category} onChange={(e) => setCategory(e.target.value)}>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c || 'Any category'}</option>)}
        </select>
        <select className={inputCls} value={impact} onChange={(e) => setImpact(e.target.value)}>
          {LEVELS.map((l) => <option key={l} value={l}>{l || 'Any impact'}</option>)}
        </select>
        <select className={inputCls} value={risk} onChange={(e) => setRisk(e.target.value)}>
          {LEVELS.map((l) => <option key={l} value={l}>{l || 'Any risk'}</option>)}
        </select>
      </div>

      <DataGrid
        data={features}
        columns={featureColumns}
        storageKey="features"
        exportName="features"
        onRowClick={(f) => openDetail(f.id)}
        isRowActive={(f) => detail?.id === f.id}
        emptyMessage="No features match the current filters."
      />
      <p className="text-[10px] text-neutral-400">j / k move selection · ← → previous / next in detail · Esc closes</p>

      <Drawer
        open={detail !== null}
        title={detail?.title ?? ''}
        onClose={() => setDetail(null)}
        onPrev={detailIndex > 0 ? () => openByOffset(-1) : undefined}
        onNext={detailIndex >= 0 && detailIndex < features.length - 1 ? () => openByOffset(1) : undefined}
      >
        {detail && (
              <div className="space-y-3">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-neutral-500">
                    <span>{detail.vendor_name}</span>·<span>{detail.release_version}</span>·
                    <span>{detail.module_name ?? 'no module'}</span>
                    <StatusBadge value={detail.impact} />
                    <StatusBadge value={detail.risk} />
                    {detail.enrichment_source && (
                      <span className="rounded bg-neutral-100 px-1 py-0.5">enriched by {detail.enrichment_source}</span>
                    )}
                  </div>
                </div>
                <SummaryBlock label="Executive summary" text={detail.exec_summary} />
                <SummaryBlock label="Technical summary" text={detail.tech_summary} />
                <SummaryBlock label="Admin summary" text={detail.admin_summary} />
                <SummaryBlock label="QA summary" text={detail.qa_summary} />
                <SummaryBlock label="Migration notes" text={detail.migration_notes} />
                <SummaryBlock label="Potential risks" text={detail.potential_risks} />
                <SummaryBlock label="Business impact" text={detail.business_impact} />
                {detail.actions.length > 0 && (
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">Recommended actions</div>
                    <ul className="mt-0.5 list-disc space-y-0.5 pl-4 text-[13px]">
                      {detail.actions.map((a) => (
                        <li key={a.id}>
                          {a.action} {a.is_mandatory && <StatusBadge value="Critical" />}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {detail.entities.length > 0 && (
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">Recognized entities</div>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {detail.entities.slice(0, 20).map((e, i) => (
                        <span key={i} className="rounded bg-neutral-100 px-1.5 py-0.5 text-[11px]">
                          <span className="text-neutral-400">{e.entity_type}:</span> {e.entity_value}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {detail.source_excerpt && (
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">
                      Source excerpt (page {detail.source_page ?? '—'})
                    </div>
                    <pre className="mt-0.5 max-h-40 overflow-y-auto whitespace-pre-wrap rounded bg-neutral-50 p-2 text-[12px] text-neutral-600">
                      {detail.source_excerpt}
                    </pre>
                  </div>
                )}
                <Link to={`/lineage?type=feature&id=${detail.id}`} className="inline-block text-xs font-medium text-accent underline">
                  View source chunk lineage →
                </Link>
              </div>
        )}
      </Drawer>
    </div>
  );
}
