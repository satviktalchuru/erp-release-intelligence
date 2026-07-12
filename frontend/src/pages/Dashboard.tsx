import { useEffect, useState } from 'react';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Link } from 'react-router-dom';
import { api, Dashboard as DashboardData } from '../api/client';
import { EmptyState, MetricCard, Panel, StatusBadge, Table, Td, formatDate } from '../components/ui';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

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

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <EmptyState message={`Backend unavailable: ${error}`} />;
  if (!data) return <EmptyState message="Loading dashboard…" />;

  const empty = data.total_features === 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-8">
        <MetricCard label="Releases" value={data.total_releases} />
        <MetricCard label="Features" value={data.total_features} />
        <MetricCard label="High-risk changes" value={data.high_risk_changes} />
        <MetricCard label="Deprecated" value={data.deprecated_count} />
        <MetricCard label="Mandatory actions" value={data.mandatory_actions} />
        <MetricCard label="QA tasks" value={data.qa_task_count} />
        <MetricCard
          label="Avg processing"
          value={data.avg_processing_seconds != null ? `${data.avg_processing_seconds}s` : '—'}
          hint="per document"
        />
        <MetricCard label="Failed stages" value={data.failed_stages} />
      </div>

      {empty ? (
        <Panel title="Getting started">
          <p className="text-neutral-500">
            No documents processed yet. Go to{' '}
            <Link to="/uploads" className="font-medium text-accent underline">
              Uploads
            </Link>{' '}
            to add an ERP release note PDF and run the pipeline.
          </p>
        </Panel>
      ) : (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2 xl:grid-cols-3">
          <Panel title="Features by vendor">
            <div className="h-48">
              <Bar data={barData(data.features_by_vendor)} options={BAR_OPTS} />
            </div>
          </Panel>
          <Panel title="Features by module">
            <div className="h-48">
              <Bar data={barData(data.features_by_module)} options={BAR_OPTS} />
            </div>
          </Panel>
          <Panel title="Change categories">
            <div className="h-48">
              <Bar data={barData(data.change_categories)} options={BAR_OPTS} />
            </div>
          </Panel>
          <Panel title="Risk distribution">
            <div className="h-48">
              <Doughnut
                data={{
                  labels: data.risk_distribution.map((d) => d.label),
                  datasets: [
                    {
                      data: data.risk_distribution.map((d) => d.value),
                      backgroundColor: PALETTE,
                    },
                  ],
                }}
                options={{ maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }}
              />
            </div>
          </Panel>
          <Panel title="QA workload by release">
            <div className="h-48">
              <Bar data={barData(data.qa_by_release)} options={BAR_OPTS} />
            </div>
          </Panel>
        </div>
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
                  <Td className="max-w-56 truncate font-medium">{f.title}</Td>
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
