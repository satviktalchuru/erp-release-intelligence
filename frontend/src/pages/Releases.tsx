import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, Release } from '../api/client';
import { EmptyState, Panel, StatusBadge, Table, Td } from '../components/ui';

const IMPACTS = ['', 'Low', 'Medium', 'High', 'Critical'];

export default function Releases() {
  const [releases, setReleases] = useState<Release[]>([]);
  const [vendor, setVendor] = useState('');
  const [version, setVersion] = useState('');
  const [module, setModule] = useState('');
  const [impact, setImpact] = useState('');
  const [risk, setRisk] = useState('');
  const [mandatoryOnly, setMandatoryOnly] = useState(false);
  const [deprecatedOnly, setDeprecatedOnly] = useState(false);
  const [selected, setSelected] = useState<Release | null>(null);

  useEffect(() => {
    const params: Record<string, string> = {};
    if (vendor) params.vendor = vendor;
    if (version) params.version = version;
    if (module) params.module = module;
    if (impact) params.impact = impact;
    if (risk) params.risk = risk;
    if (mandatoryOnly) params.mandatory_only = 'true';
    if (deprecatedOnly) params.deprecated_only = 'true';
    api.releases(params).then(setReleases).catch(() => {});
  }, [vendor, version, module, impact, risk, mandatoryOnly, deprecatedOnly]);

  const inputCls = 'rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none';

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-neutral-200 bg-white px-3 py-2">
        <input className={inputCls} placeholder="Vendor" value={vendor} onChange={(e) => setVendor(e.target.value)} />
        <input className={inputCls} placeholder="Version" value={version} onChange={(e) => setVersion(e.target.value)} />
        <input className={inputCls} placeholder="Module" value={module} onChange={(e) => setModule(e.target.value)} />
        <select className={inputCls} value={impact} onChange={(e) => setImpact(e.target.value)}>
          {IMPACTS.map((i) => (
            <option key={i} value={i}>{i || 'Any impact'}</option>
          ))}
        </select>
        <select className={inputCls} value={risk} onChange={(e) => setRisk(e.target.value)}>
          {IMPACTS.map((i) => (
            <option key={i} value={i}>{i || 'Any risk'}</option>
          ))}
        </select>
        <label className="flex items-center gap-1 text-xs text-neutral-600">
          <input type="checkbox" checked={mandatoryOnly} onChange={(e) => setMandatoryOnly(e.target.checked)} />
          Mandatory only
        </label>
        <label className="flex items-center gap-1 text-xs text-neutral-600">
          <input type="checkbox" checked={deprecatedOnly} onChange={(e) => setDeprecatedOnly(e.target.checked)} />
          Deprecated only
        </label>
      </div>

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <Panel title={`Releases (${releases.length})`}>
            {releases.length === 0 ? (
              <EmptyState message="No releases match the current filters." />
            ) : (
              <Table headers={['Vendor', 'Version', 'Date', 'Features', 'High risk', 'Mandatory', 'DQ']}>
                {releases.map((r) => (
                  <tr
                    key={r.id}
                    onClick={() => setSelected(r)}
                    className={`cursor-pointer hover:bg-neutral-50 ${selected?.id === r.id ? 'bg-accent-soft' : ''}`}
                  >
                    <Td className="font-medium">{r.vendor_name}</Td>
                    <Td>{r.version}</Td>
                    <Td className="text-neutral-500">{r.release_date ?? '—'}</Td>
                    <Td>{r.feature_count}</Td>
                    <Td>{r.high_risk_count}</Td>
                    <Td>{r.mandatory_count}</Td>
                    <Td>{r.dq_status ? <StatusBadge value={r.dq_status} /> : '—'}</Td>
                  </tr>
                ))}
              </Table>
            )}
          </Panel>
        </div>
        <Panel title="Release detail">
          {!selected ? (
            <EmptyState message="Select a release to inspect it." />
          ) : (
            <dl className="space-y-1.5 text-[13px]">
              <Row label="Vendor" value={selected.vendor_name} />
              <Row label="Version" value={selected.version} />
              <Row label="Release date" value={selected.release_date ?? '—'} />
              <Row label="Source PDF" value={selected.source_file ?? '—'} />
              <Row label="Modules affected" value={selected.modules.join(', ') || '—'} />
              <Row label="Feature count" value={String(selected.feature_count)} />
              <Row label="High-risk count" value={String(selected.high_risk_count)} />
              <Row label="Mandatory actions" value={String(selected.mandatory_count)} />
              <Row label="Data quality" value={selected.dq_status ?? '—'} />
              <div className="pt-2">
                <Link to={`/features?release_id=${selected.id}`} className="text-xs font-medium text-accent underline">
                  View features →
                </Link>
              </div>
            </dl>
          )}
        </Panel>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3 border-b border-neutral-100 pb-1.5">
      <dt className="shrink-0 text-neutral-500">{label}</dt>
      <dd className="text-right font-medium">{value}</dd>
    </div>
  );
}
