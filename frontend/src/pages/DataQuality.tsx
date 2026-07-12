import { useEffect, useState } from 'react';
import { api, DQRun } from '../api/client';
import { EmptyState, Panel, StatusBadge, Table, Td, formatDate } from '../components/ui';

export default function DataQuality() {
  const [runs, setRuns] = useState<DQRun[]>([]);
  const [message, setMessage] = useState('');

  const refresh = () => api.dqRuns().then(setRuns).catch(() => {});

  useEffect(() => {
    refresh();
  }, []);

  const trigger = async () => {
    try {
      await api.triggerDq();
      setMessage('Validation run triggered');
      refresh();
    } catch (e) {
      setMessage((e as Error).message);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between rounded-md border border-neutral-200 bg-white px-3 py-2">
        <span className="text-xs text-neutral-500">
          Validation checks run automatically after every pipeline load; trigger one manually anytime.
        </span>
        <button onClick={trigger} className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white">
          Run checks now
        </button>
      </div>
      {message && <div className="rounded border border-neutral-200 bg-white px-3 py-2 text-xs text-neutral-600">{message}</div>}

      {runs.length === 0 ? (
        <EmptyState message="No validation runs recorded yet." />
      ) : (
        runs.map((run) => (
          <Panel
            key={run.id}
            title={`Validation run #${run.id}${run.run_id ? ` (pipeline run ${run.run_id})` : ' (manual)'}`}
            actions={<StatusBadge value={run.status} />}
          >
            <Table headers={['Check', 'Status', 'Rows checked', 'Rows failed', 'Severity', 'Last run', 'Details']}>
              {run.results.map((r) => (
                <tr key={r.id}>
                  <Td className="font-mono text-[12px]">{r.check_name}</Td>
                  <Td><StatusBadge value={r.status} /></Td>
                  <Td className="tabular-nums">{r.rows_checked}</Td>
                  <Td className={`tabular-nums ${r.rows_failed > 0 ? 'font-semibold text-red-600' : ''}`}>{r.rows_failed}</Td>
                  <Td>{r.severity}</Td>
                  <Td className="whitespace-nowrap text-neutral-500">{formatDate(r.ran_at)}</Td>
                  <Td className="max-w-64 text-[11px] text-neutral-400">{r.details ?? '—'}</Td>
                </tr>
              ))}
            </Table>
          </Panel>
        ))
      )}
    </div>
  );
}
