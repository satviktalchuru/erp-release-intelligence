import { useEffect, useState } from 'react';
import { api, PipelineRun } from '../api/client';
import { EmptyState, Panel, StatusBadge, formatDate } from '../components/ui';

function StageRow({ log }: { log: PipelineRun['logs'][number] }) {
  return (
    <li className="relative pl-6">
      <span
        className={`absolute left-0 top-1 h-3 w-3 rounded-full border-2 ${
          log.status === 'completed'
            ? 'border-emerald-400 bg-emerald-100'
            : log.status === 'failed'
              ? 'border-red-400 bg-red-100'
              : 'border-blue-400 bg-blue-100'
        }`}
      />
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
        <span className="text-[13px] font-medium">{log.stage}</span>
        <StatusBadge value={log.status} />
        {log.duration_ms != null && (
          <span className="text-[11px] text-neutral-400">{(log.duration_ms / 1000).toFixed(2)}s</span>
        )}
      </div>
      <div className="mt-0.5 flex flex-wrap gap-x-4 text-[11px] text-neutral-500">
        {log.started_at && <span>start {formatDate(log.started_at)}</span>}
        {log.finished_at && <span>end {formatDate(log.finished_at)}</span>}
        {log.input_rows != null && <span>in {log.input_rows}</span>}
        {log.output_rows != null && <span>out {log.output_rows}</span>}
        {log.chunk_count != null && <span>chunks {log.chunk_count}</span>}
        {log.warning_count > 0 && <span className="text-amber-600">warnings {log.warning_count}</span>}
        {log.retry_count > 0 && <span>retries {log.retry_count}</span>}
      </div>
      {log.error && (
        <pre className="mt-1 overflow-x-auto rounded bg-red-50 p-2 text-[11px] text-red-700">{log.error}</pre>
      )}
    </li>
  );
}

export default function PipelineRuns() {
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [expanded, setExpanded] = useState<number | null>(null);

  useEffect(() => {
    const load = () => api.pipelineRuns().then((r) => {
      setRuns(r);
      setExpanded((prev) => prev ?? r[0]?.id ?? null);
    }).catch(() => {});
    load();
    const interval = setInterval(load, 4000);
    return () => clearInterval(interval);
  }, []);

  if (runs.length === 0) return <EmptyState message="No pipeline runs yet. Process an upload first." />;

  return (
    <div className="space-y-3">
      {runs.map((run) => (
        <Panel
          key={run.id}
          title={`Run #${run.id} — ${run.file_name ?? `upload ${run.upload_id}`}`}
          actions={
            <div className="flex items-center gap-2">
              <StatusBadge value={run.status} />
              {run.status === 'running' && (
                <button
                  onClick={() => api.cancelRun(run.id).catch(() => {})}
                  className="rounded border border-red-300 px-2 py-0.5 text-[11px] font-medium text-red-700 hover:bg-red-50"
                >
                  Cancel
                </button>
              )}
              {(run.status === 'failed' || run.status === 'cancelled') && (
                <button
                  onClick={() => api.processUpload(run.upload_id).catch(() => {})}
                  className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] font-medium hover:border-accent hover:text-accent"
                >
                  Retry
                </button>
              )}
              <button
                onClick={() => setExpanded(expanded === run.id ? null : run.id)}
                className="text-[11px] text-accent underline"
              >
                {expanded === run.id ? 'collapse' : 'expand'}
              </button>
            </div>
          }
        >
          <div className="mb-2 flex flex-wrap gap-x-4 text-[11px] text-neutral-500">
            <span>started {formatDate(run.started_at)}</span>
            {run.finished_at && <span>finished {formatDate(run.finished_at)}</span>}
            {run.retry_count > 0 && <span>retry #{run.retry_count}</span>}
          </div>
          {run.error && (
            <pre className="mb-2 overflow-x-auto rounded bg-red-50 p-2 text-[11px] text-red-700">{run.error}</pre>
          )}
          {expanded === run.id && (
            <ol className="space-y-3 border-l border-neutral-200 pb-1 [&>li]:-ml-px">
              {run.logs.map((log) => (
                <StageRow key={log.id} log={log} />
              ))}
            </ol>
          )}
        </Panel>
      ))}
    </div>
  );
}
