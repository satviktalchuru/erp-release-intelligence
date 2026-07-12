import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, QATask } from '../api/client';
import { EmptyState, Panel, StatusBadge, Table, Td } from '../components/ui';

const TASK_TYPES = [
  { value: '', label: 'All task types' },
  { value: 'regression', label: 'Regression checklist' },
  { value: 'smoke', label: 'Smoke tests' },
  { value: 'edge_case', label: 'Edge cases' },
  { value: 'validation', label: 'Validation checklist' },
  { value: 'acceptance', label: 'Acceptance criteria' },
  { value: 'risk_area', label: 'Risk areas' },
];

export default function QATasks() {
  const [tasks, setTasks] = useState<QATask[]>([]);
  const [taskType, setTaskType] = useState('');
  const [priority, setPriority] = useState('');

  useEffect(() => {
    const params: Record<string, string> = {};
    if (taskType) params.task_type = taskType;
    if (priority) params.priority = priority;
    api.qaTasks(params).then(setTasks).catch(() => {});
  }, [taskType, priority]);

  const inputCls = 'rounded border border-neutral-300 px-2 py-1 text-xs focus:border-accent focus:outline-none';

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-neutral-200 bg-white px-3 py-2">
        <select className={inputCls} value={taskType} onChange={(e) => setTaskType(e.target.value)}>
          {TASK_TYPES.map((t) => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </select>
        <select className={inputCls} value={priority} onChange={(e) => setPriority(e.target.value)}>
          {['', 'Low', 'Medium', 'High', 'Critical'].map((p) => (
            <option key={p} value={p}>{p || 'Any priority'}</option>
          ))}
        </select>
      </div>

      <Panel title={`QA tasks (${tasks.length})`}>
        {tasks.length === 0 ? (
          <EmptyState message="No QA tasks generated yet." />
        ) : (
          <Table headers={['Task', 'Type', 'Feature', 'Release', 'Priority', 'Risk', 'Owner role', 'Page', 'Reason']}>
            {tasks.map((t) => (
              <tr key={t.id} className="hover:bg-neutral-50">
                <Td className="max-w-72 font-medium">{t.title}</Td>
                <Td className="whitespace-nowrap text-neutral-500">{t.task_type}</Td>
                <Td className="max-w-48 truncate">
                  <Link to={`/lineage?type=qa_task&id=${t.id}`} className="text-accent hover:underline">
                    {t.feature_title ?? `#${t.feature_id}`}
                  </Link>
                </Td>
                <Td className="whitespace-nowrap">{t.release_version ?? '—'}</Td>
                <Td><StatusBadge value={t.priority} /></Td>
                <Td><StatusBadge value={t.risk_level} /></Td>
                <Td className="whitespace-nowrap">{t.owner_role ?? '—'}</Td>
                <Td>{t.source_page ?? '—'}</Td>
                <Td className="max-w-64 text-[11px] text-neutral-400">{t.generated_reason}</Td>
              </tr>
            ))}
          </Table>
        )}
      </Panel>
    </div>
  );
}
