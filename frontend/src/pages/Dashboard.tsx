import { useEffect, useMemo, useState } from 'react';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut, Line } from 'react-chartjs-2';
import { Link, useNavigate } from 'react-router-dom';
import {
  api,
  Dashboard as DashboardData,
  ModuleRiskMatrix,
  Release,
  ReleaseComparison,
  Trends,
} from '../api/client';
import { EmptyState, MetricCard, Panel, StatusBadge, Table, Td, formatDate } from '../components/ui';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, LineElement, PointElement, Tooltip, Legend);

const BAR_COLOR = 'oklch(52% 0.14 250)';
const PALETTE = [
  'oklch(52% 0.14 250)',
  'oklch(65% 0.12 160)',
  'oklch(70% 0.14 70)',
  'oklch(60% 0.15 25)',
  'oklch(55% 0.1 300)',
  'oklch(75% 0.08 200)',
];

function barData(data: { label: string; value: number }[]) {
  return {
    labels: data.map((d) => d.label),
    datasets: [{ data: data.map((d) => d.value), backgroundColor: BAR_COLOR, borderRadius: 2 }],
  };
}

const BAR_OPTS = {
  plugins: { legend: { display: false } },
  scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
  maintainAspectRatio: false,
} as const;

/** Chart click → /features?<filterKey>=<clicked label> */
function useDrilldown() {
  const navigate = useNavigate();
  return (filterKey: string, labels: string[]) => ({
    onClick: (_evt: unknown, elements: { index: number }[]) => {
      if (elements.length > 0) {
        navigate(`/features?${filterKey}=${encodeURIComponent(labels[elements[0].index])}`);
      }
    },
  });
}

function HeatCell({ value, max, module, risk }: { value: number; max: number; module: string; risk: string }) {
  const navigate = useNavigate();
  const intensity = max > 0 ? value / max : 0;
  const bg =
    value === 0
      ? 'transparent'
      : `oklch(${95 - intensity * 40}% ${0.03 + intensity * 0.12} ${risk === 'Critical' || risk === 'High' ? 25 : 250})`;
  return (
    <button
      onClick={() => value > 0 && navigate(`/features?module=${encodeURIComponent(module)}&risk=${risk}`)}
      className={`h-8 w-full rounded-sm border border-neutral-100 text-[11px] tabular-nums ${value > 0 ? 'cursor-pointer font-medium hover:ring-1 hover:ring-accent' : 'text-neutral-300'}`}
      style={{ backgroundColor: bg }}
      title={`${module} × ${risk}: ${value}`}
    >
      {value || '·'}
    </button>
  );
}

function ModuleRiskHeatmap({ matrix }: { matrix: ModuleRiskMatrix }) {
  const max = Math.max(1, ...matrix.cells.flatMap((c) => c.counts));
  return (
    <div className="grid gap-1" style={{ gridTemplateColumns: `minmax(110px,1.4fr) repeat(${matrix.risk_levels.length}, 1fr)` }}>
      <div />
      {matrix.risk_levels.map((risk) => (
        <div key={risk} className="text-center text-[11px] font-semibold uppercase tracking-wide text-neutral-500">{risk}</div>
      ))}
      {matrix.cells.map((cell) => (
        <div key={cell.module} className="contents">
          <div className="truncate self-center pr-1 text-[12px]" title={cell.module}>{cell.module}</div>
          {cell.counts.map((count, i) => (
            <HeatCell key={i} value={count} max={max} module={cell.module} risk={matrix.risk_levels[i]} />
          ))}
        </div>
      ))}
    </div>
  );
}

function CompareReleases({ releases }: { releases: Release[] }) {
  const [left, setLeft] = useState<number | ''>('');
  const [right, setRight] = useState<number | ''>('');
  const [result, setResult] = useState<ReleaseComparison | null>(null);

  useEffect(() => {
    if (left && right && left !== right) {
      api.releaseComparison([left, right]).then(setResult).catch(() => setResult(null));
    }
  }, [left, right]);

  const selectCls = 'rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none';
  const rows: [string, (b: ReleaseComparison['releases'][number]) => number][] = [
    ['Features', (b) => b.feature_count],
    ['High/Critical risk', (b) => b.risks.High + b.risks.Critical],
    ['Mandatory', (b) => b.mandatory_count],
    ['Deprecated', (b) => b.deprecated_count],
    ['QA tasks', (b) => b.qa_task_count],
  ];

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <select className={selectCls} value={left} onChange={(e) => setLeft(Number(e.target.value) || '')}>
          <option value="">Baseline release…</option>
          {releases.map((r) => <option key={r.id} value={r.id}>{r.vendor_name} {r.version}</option>)}
        </select>
        <span className="text-neutral-400">vs</span>
        <select className={selectCls} value={right} onChange={(e) => setRight(Number(e.target.value) || '')}>
          <option value="">Compare to…</option>
          {releases.map((r) => <option key={r.id} value={r.id}>{r.vendor_name} {r.version}</option>)}
        </select>
      </div>
      {result && result.releases.length === 2 && (
        <Table headers={['Metric', `${result.releases[0].vendor} ${result.releases[0].version}`, `${result.releases[1].vendor} ${result.releases[1].version}`, 'Δ']}>
          {rows.map(([label, get]) => {
            const a = get(result.releases[0]);
            const b = get(result.releases[1]);
            const delta = b - a;
            return (
              <tr key={label}>
                <Td className="font-medium">{label}</Td>
                <Td className="tabular-nums">{a}</Td>
                <Td className="tabular-nums">{b}</Td>
                <Td className={`tabular-nums font-semibold ${delta > 0 ? 'text-orange-600' : delta < 0 ? 'text-emerald-600' : 'text-neutral-400'}`}>
                  {delta > 0 ? `+${delta}` : delta}
                </Td>
              </tr>
            );
          })}
        </Table>
      )}
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [matrix, setMatrix] = useState<ModuleRiskMatrix | null>(null);
  const [trendData, setTrendData] = useState<Trends | null>(null);
  const [releases, setReleases] = useState<Release[]>([]);
  const [error, setError] = useState('');
  const drill = useDrilldown();

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
    api.moduleRiskMatrix().then(setMatrix).catch(() => {});
    api.trends().then(setTrendData).catch(() => {});
    api.releases().then(setReleases).catch(() => {});
  }, []);

  const trendChart = useMemo(() => {
    if (!trendData || trendData.buckets.length === 0) return null;
    return {
      labels: trendData.buckets,
      datasets: trendData.series.flatMap((s, i) => [
        {
          label: `${s.vendor} features`,
          data: s.points.map((p) => p.features),
          borderColor: PALETTE[i % PALETTE.length],
          backgroundColor: PALETTE[i % PALETTE.length],
          tension: 0.2,
        },
        {
          label: `${s.vendor} high-risk`,
          data: s.points.map((p) => p.high_risk),
          borderColor: PALETTE[(i + 3) % PALETTE.length],
          borderDash: [4, 3],
          backgroundColor: 'transparent',
          tension: 0.2,
        },
      ]),
    };
  }, [trendData]);

  if (error) return <EmptyState message={`Backend unavailable: ${error}`} />;
  if (!data) return <EmptyState message="Loading dashboard…" />;

  const empty = data.total_features === 0;
  const kpis: { label: string; value: React.ReactNode; to: string; hint?: string }[] = [
    { label: 'Releases', value: data.total_releases, to: '/releases' },
    { label: 'Features', value: data.total_features, to: '/features' },
    { label: 'High-risk changes', value: data.high_risk_changes, to: '/features?risk=Critical' },
    { label: 'Deprecated', value: data.deprecated_count, to: '/features?deprecated_only=true' },
    { label: 'Mandatory actions', value: data.mandatory_actions, to: '/features?mandatory_only=true' },
    { label: 'QA tasks', value: data.qa_task_count, to: '/qa-tasks' },
    {
      label: 'Avg processing',
      value: data.avg_processing_seconds != null ? `${data.avg_processing_seconds}s` : '—',
      to: '/pipeline-runs',
      hint: 'per document',
    },
    { label: 'Failed stages', value: data.failed_stages, to: '/pipeline-runs' },
  ];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-8">
        {kpis.map((kpi) => (
          <Link key={kpi.label} to={kpi.to} className="block rounded-md transition-shadow hover:shadow-sm hover:ring-1 hover:ring-accent">
            <MetricCard label={kpi.label} value={kpi.value} hint={kpi.hint} />
          </Link>
        ))}
      </div>

      {empty ? (
        <Panel title="Getting started">
          <p className="text-neutral-500">
            No documents processed yet. Go to{' '}
            <Link to="/uploads" className="font-medium text-accent underline">Uploads</Link>{' '}
            to add an ERP release note PDF and run the pipeline.
          </p>
        </Panel>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
            <Panel title="Module × risk heatmap">
              {matrix && matrix.cells.length > 0 ? (
                <ModuleRiskHeatmap matrix={matrix} />
              ) : (
                <EmptyState message="No module data yet" />
              )}
            </Panel>
            <Panel title="Trend by release month">
              {trendChart ? (
                <div className="h-56">
                  <Line
                    data={trendChart}
                    options={{
                      maintainAspectRatio: false,
                      plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } } },
                      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
                    }}
                  />
                </div>
              ) : (
                <EmptyState message="Trends appear when releases have dates" />
              )}
            </Panel>
          </div>

          <Panel title="Compare releases">
            {releases.length >= 2 ? (
              <CompareReleases releases={releases} />
            ) : (
              <EmptyState message="Process a second release to enable comparison" />
            )}
          </Panel>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2 xl:grid-cols-4">
            <Panel title="Features by vendor">
              <div className="h-44">
                <Bar
                  data={barData(data.features_by_vendor)}
                  options={{ ...BAR_OPTS, ...drill('vendor', data.features_by_vendor.map((d) => d.label)) }}
                />
              </div>
            </Panel>
            <Panel title="Features by module">
              <div className="h-44">
                <Bar
                  data={barData(data.features_by_module)}
                  options={{ ...BAR_OPTS, ...drill('module', data.features_by_module.map((d) => d.label)) }}
                />
              </div>
            </Panel>
            <Panel title="Change categories">
              <div className="h-44">
                <Bar
                  data={barData(data.change_categories)}
                  options={{ ...BAR_OPTS, ...drill('category', data.change_categories.map((d) => d.label)) }}
                />
              </div>
            </Panel>
            <Panel title="Risk distribution">
              <div className="h-44">
                <Doughnut
                  data={{
                    labels: data.risk_distribution.map((d) => d.label),
                    datasets: [{ data: data.risk_distribution.map((d) => d.value), backgroundColor: PALETTE }],
                  }}
                  options={{
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'right' } },
                    ...drill('risk', data.risk_distribution.map((d) => d.label)),
                  }}
                />
              </div>
            </Panel>
          </div>
        </>
      )}

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-3">
        <Panel title="Recent uploads">
          {data.recent_uploads.length === 0 ? (
            <EmptyState message="No uploads yet" />
          ) : (
            <Table headers={['File', 'Status', 'Uploaded']}>
              {data.recent_uploads.map((u) => (
                <tr key={u.id}>
                  <Td className="font-medium">{u.file_name}</Td>
                  <Td><StatusBadge value={u.status} /></Td>
                  <Td className="text-neutral-500">{formatDate(u.uploaded_at)}</Td>
                </tr>
              ))}
            </Table>
          )}
        </Panel>
        <Panel title="Highest-risk features">
          {data.highest_risk_features.length === 0 ? (
            <EmptyState message="No high-risk features" />
          ) : (
            <Table headers={['Feature', 'Risk', 'Category']}>
              {data.highest_risk_features.map((f) => (
                <tr key={f.id}>
                  <Td className="max-w-56 truncate font-medium">
                    <Link to={`/lineage?type=feature&id=${f.id}`} className="hover:text-accent">{f.title}</Link>
                  </Td>
                  <Td><StatusBadge value={f.risk} /></Td>
                  <Td className="text-neutral-500">{f.category}</Td>
                </tr>
              ))}
            </Table>
          )}
        </Panel>
        <Panel title="Upcoming mandatory actions">
          {data.mandatory_action_list.length === 0 ? (
            <EmptyState message="No mandatory actions" />
          ) : (
            <Table headers={['Action', 'Priority', 'Page']}>
              {data.mandatory_action_list.map((a) => (
                <tr key={a.id}>
                  <Td className="max-w-64">{a.action}</Td>
                  <Td><StatusBadge value={a.priority} /></Td>
                  <Td className="text-neutral-500">{a.source_page ?? '—'}</Td>
                </tr>
              ))}
            </Table>
          )}
        </Panel>
      </div>
    </div>
  );
}
