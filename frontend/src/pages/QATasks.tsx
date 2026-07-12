import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ColumnDef } from '@tanstack/react-table';
import { api, QATask } from '../api/client';
import DataGrid from '../components/DataGrid';
import { StatusBadge } from '../components/ui';

const TASK_TYPES = [
  { value: '', label: 'All task types' },
  { value: 'regression', label: 'Regression checklist' },
  { value: 'smoke', label: 'Smoke tests' },
  { value: 'edge_case', label: 'Edge cases' },
  { value: 'validation', label: 'Validation checklist' },
  { value: 'acceptance', label: 'Acceptance criteria' },
  { value: 'risk_area', label: 'Risk areas' },
];

const qaColumns: ColumnDef<QATask, any>[] = [
  { accessorKey: 'title', header: 'Task', size: 280,
    cell: (ctx) => <span className="font-medium">{ctx.getValue()}</span> },
  { accessorKey: 'task_type', header: 'Type', size: 100,
    cell: (ctx) => <span className="text-neutral-500">{ctx.getValue()}</span> },
  { accessorKey: 'feature_title', header: 'Feature', size: 180,
    cell: (ctx) => (
      <Link to={`/lineage?type=qa_task&id=${ctx.row.original.id}`} className="text-accent hover:underline">
        {ctx.getValue() ?? `#${ctx.row.original.feature_id}`}
      </Link>
    ) },
  { accessorKey: 'release_version', header: 'Release', size: 95 },
  { accessorKey: 'priority', header: 'Priority', size: 85,
    cell: (ctx) => <StatusBadge value={ctx.getValue()} /> },
  { accessorKey: 'risk_level', header: 'Risk', size: 85,
    cell: (ctx) => <StatusBadge value={ctx.getValue()} /> },
  { accessorKey: 'owner_role', header: 'Owner role', size: 130 },
  { accessorKey: 'source_page', header: 'Page', size: 60,
    cell: (ctx) => ctx.getValue() ?? '—' },
  { accessorKey: 'generated_reason', header: 'Reason', size: 240,
    cell: (ctx) => <span className="text-[11px] text-neutral-400">{ctx.getValue()}</span> },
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

      <DataGrid
        data={tasks}
        columns={qaColumns}
        storageKey="qa-tasks"
        exportName="qa-tasks"
        emptyMessage="No QA tasks generated yet."
      />
    </div>
  );
}
