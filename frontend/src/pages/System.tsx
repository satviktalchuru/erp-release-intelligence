import { FormEvent, useEffect, useState } from 'react';
import { api, SystemHealth, SystemSettings } from '../api/client';
import { EmptyState, MetricCard, Panel, StatusBadge, Table, Td, formatBytes, formatDate } from '../components/ui';

export default function System() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('');
  const [message, setMessage] = useState('');

  useEffect(() => {
    const load = () => api.systemHealth().then(setHealth).catch(() => setHealth(null));
    load();
    const interval = setInterval(load, 5000);
    api.getSettings().then((s) => {
      setSettings(s);
      setModel(s.openai_model);
    }).catch(() => {});
    return () => clearInterval(interval);
  }, []);

  const saveSettings = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const update: Record<string, string> = {};
      if (apiKey.trim()) update.openai_api_key = apiKey.trim();
      if (model.trim()) update.openai_model = model.trim();
      const { updated } = await api.updateSettings(update);
      setMessage(updated.length ? `Saved: ${updated.join(', ')}` : 'Nothing to save');
      setApiKey('');
      api.getSettings().then(setSettings).catch(() => {});
    } catch (err) {
      setMessage((err as Error).message);
    }
  };

  if (!health) return <EmptyState message="Loading system status…" />;

  const inputCls = 'w-full rounded border border-neutral-300 px-2.5 py-1.5 text-xs focus:border-accent focus:outline-none';

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
        <MetricCard
          label="Database"
          value={health.database.ok ? 'OK' : 'DOWN'}
          hint={health.database.pgvector_version ? `pgvector ${health.database.pgvector_version}` : 'pgvector missing'}
        />
        <MetricCard label="Disk free" value={formatBytes(health.disk.free_bytes)} hint={`of ${formatBytes(health.disk.total_bytes)}`} />
        <MetricCard label="Landing zone" value={formatBytes(health.disk.landing_bytes)} hint="uploaded PDFs" />
        <MetricCard label="Bronze store" value={formatBytes(health.disk.bronze_bytes)} hint="raw extraction" />
        <MetricCard label="Enrichment" value={health.modes.enrichment} hint={health.modes.openai_model} />
        <MetricCard label="Embeddings" value={health.modes.embeddings} hint={`${health.modes.embedding_model} · ${health.modes.embedding_dim}d`} />
      </div>

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
        <Panel title="Processing queue">
          <div className="flex flex-wrap items-center gap-2">
            {Object.entries(health.queue.upload_status_counts).map(([status, count]) => (
              <span key={status} className="flex items-center gap-1.5 rounded border border-neutral-200 px-2 py-1">
                <StatusBadge value={status} />
                <span className="text-sm font-semibold tabular-nums">{count}</span>
              </span>
            ))}
            {Object.keys(health.queue.upload_status_counts).length === 0 && (
              <span className="text-neutral-400">No uploads yet</span>
            )}
          </div>
          {health.queue.running_run_id && (
            <div className="mt-2 rounded bg-blue-50 px-2 py-1.5 text-xs text-blue-700">
              Run #{health.queue.running_run_id} in progress
              {health.queue.active_stage && <> — stage: {health.queue.active_stage}</>}
            </div>
          )}
        </Panel>

        <Panel title="Settings">
          <form onSubmit={saveSettings} className="space-y-2">
            <label className="block">
              <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">
                OpenAI API key {settings?.openai_api_key ? `(current: ${settings.openai_api_key})` : '(not set — rules fallback active)'}
              </span>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="sk-… (write-only)"
                autoComplete="off"
                className={inputCls}
              />
            </label>
            <label className="block">
              <span className="text-[11px] font-semibold uppercase tracking-wide text-neutral-500">Chat model</span>
              <input value={model} onChange={(e) => setModel(e.target.value)} className={inputCls} />
            </label>
            <div className="flex items-center gap-2">
              <button type="submit" className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white">
                Save settings
              </button>
              {message && <span className="text-xs text-neutral-500">{message}</span>}
            </div>
            <p className="text-[11px] text-neutral-400">
              Environment variables take precedence over values saved here. Embedding dimension is fixed at{' '}
              {settings?.embedding_dim ?? 384}.
            </p>
          </form>
        </Panel>
      </div>

      <Panel title="Recent stage failures">
        {health.recent_failures.length === 0 ? (
          <EmptyState message="No failed stages recorded." />
        ) : (
          <Table headers={['Run', 'Stage', 'Error', 'When']}>
            {health.recent_failures.map((f, i) => (
              <tr key={i}>
                <Td className="tabular-nums">#{f.run_id}</Td>
                <Td className="whitespace-nowrap font-medium">{f.stage}</Td>
                <Td className="max-w-96 text-[11px] text-red-700">{f.error}</Td>
                <Td className="whitespace-nowrap text-neutral-500">{formatDate(f.finished_at)}</Td>
              </tr>
            ))}
          </Table>
        )}
      </Panel>
    </div>
  );
}
