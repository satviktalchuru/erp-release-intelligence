import { useMemo, useState } from 'react';
import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  SortingState,
  useReactTable,
  VisibilityState,
} from '@tanstack/react-table';

interface DataGridProps<T> {
  data: T[];
  columns: ColumnDef<T, any>[];
  storageKey: string;
  exportName?: string;
  onRowClick?: (row: T) => void;
  isRowActive?: (row: T) => boolean;
  emptyMessage?: string;
}

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function csvEscape(value: unknown): string {
  const s = value == null ? '' : String(value);
  return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
}

export default function DataGrid<T>({
  data,
  columns,
  storageKey,
  exportName,
  onRowClick,
  isRowActive,
  emptyMessage = 'No rows.',
}: DataGridProps<T>) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>(() =>
    loadJson(`grid:${storageKey}:columns`, {}),
  );
  const [density, setDensity] = useState<'compact' | 'comfortable'>(() =>
    loadJson(`grid:${storageKey}:density`, 'compact'),
  );
  const [columnsMenuOpen, setColumnsMenuOpen] = useState(false);

  const table = useReactTable({
    data,
    columns,
    state: { sorting, columnVisibility },
    onSortingChange: setSorting,
    onColumnVisibilityChange: (updater) => {
      setColumnVisibility((old) => {
        const next = typeof updater === 'function' ? updater(old) : updater;
        localStorage.setItem(`grid:${storageKey}:columns`, JSON.stringify(next));
        return next;
      });
    },
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    columnResizeMode: 'onChange',
    initialState: { pagination: { pageSize: 25 } },
  });

  const rowPad = density === 'compact' ? 'py-1' : 'py-2';

  const exportCsv = () => {
    const visible = table.getVisibleLeafColumns().filter((c) => c.id !== '_actions');
    const header = visible.map((c) => csvEscape(typeof c.columnDef.header === 'string' ? c.columnDef.header : c.id));
    const lines = table.getSortedRowModel().rows.map((row) =>
      visible.map((col) => csvEscape(row.getValue(col.id))).join(','),
    );
    const blob = new Blob([[header.join(','), ...lines].join('\n')], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${exportName ?? storageKey}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const pageCount = table.getPageCount();
  const pageIndex = table.getState().pagination.pageIndex;
  const totalRows = table.getSortedRowModel().rows.length;

  const toggleDensity = () => {
    const next = density === 'compact' ? 'comfortable' : 'compact';
    setDensity(next);
    localStorage.setItem(`grid:${storageKey}:density`, JSON.stringify(next));
  };

  const controlCls =
    'rounded border border-neutral-300 bg-white px-2 py-0.5 text-[11px] text-neutral-600 hover:border-accent hover:text-accent';

  const allColumns = useMemo(() => table.getAllLeafColumns().filter((c) => c.id !== '_actions'), [table]);

  return (
    <div>
      <div className="mb-1.5 flex items-center gap-1.5">
        <span className="mr-auto text-[11px] tabular-nums text-neutral-400">{totalRows} rows</span>
        <div className="relative">
          <button className={controlCls} onClick={() => setColumnsMenuOpen((o) => !o)}>
            Columns
          </button>
          {columnsMenuOpen && (
            <div className="absolute right-0 z-20 mt-1 w-44 rounded border border-neutral-200 bg-white p-1.5 shadow-md">
              {allColumns.map((column) => (
                <label key={column.id} className="flex items-center gap-1.5 rounded px-1.5 py-0.5 text-[12px] hover:bg-neutral-50">
                  <input
                    type="checkbox"
                    checked={column.getIsVisible()}
                    onChange={column.getToggleVisibilityHandler()}
                  />
                  {typeof column.columnDef.header === 'string' ? column.columnDef.header : column.id}
                </label>
              ))}
            </div>
          )}
        </div>
        <button className={controlCls} onClick={toggleDensity}>
          {density === 'compact' ? 'Comfortable' : 'Compact'}
        </button>
        {exportName !== undefined && (
          <button className={controlCls} onClick={exportCsv}>
            Export CSV
          </button>
        )}
      </div>

      <div className="overflow-x-auto rounded-md border border-neutral-200 bg-white">
        <table className="w-full border-collapse text-left" style={{ width: table.getCenterTotalSize() }}>
          <thead className="sticky top-0 z-10 bg-neutral-50">
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id} className="border-b border-neutral-200">
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    style={{ width: header.getSize() }}
                    className="relative select-none px-2 py-1.5 text-[11px] font-semibold uppercase tracking-wide text-neutral-500"
                  >
                    <button
                      className="flex w-full items-center gap-1 text-left uppercase hover:text-neutral-800"
                      onClick={header.column.getToggleSortingHandler()}
                    >
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      <span className="text-accent">
                        {{ asc: '▲', desc: '▼' }[header.column.getIsSorted() as string] ?? ''}
                      </span>
                    </button>
                    <span
                      onMouseDown={header.getResizeHandler()}
                      onTouchStart={header.getResizeHandler()}
                      className="absolute right-0 top-0 h-full w-1 cursor-col-resize hover:bg-accent/40"
                    />
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {table.getRowModel().rows.length === 0 ? (
              <tr>
                <td colSpan={table.getVisibleLeafColumns().length} className="py-8 text-center text-neutral-400">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              table.getRowModel().rows.map((row) => (
                <tr
                  key={row.id}
                  onClick={() => onRowClick?.(row.original)}
                  className={`${onRowClick ? 'cursor-pointer' : ''} hover:bg-neutral-50 ${
                    isRowActive?.(row.original) ? 'bg-accent-soft' : ''
                  }`}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} style={{ width: cell.column.getSize() }} className={`px-2 align-top ${rowPad}`}>
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {pageCount > 1 && (
        <div className="mt-1.5 flex items-center justify-end gap-2 text-[11px] text-neutral-500">
          <button className={controlCls} onClick={() => table.previousPage()} disabled={!table.getCanPreviousPage()}>
            ← Prev
          </button>
          <span className="tabular-nums">
            page {pageIndex + 1} / {pageCount}
          </span>
          <button className={controlCls} onClick={() => table.nextPage()} disabled={!table.getCanNextPage()}>
            Next →
          </button>
          <select
            className="rounded border border-neutral-300 px-1 py-0.5 text-[11px]"
            value={table.getState().pagination.pageSize}
            onChange={(e) => table.setPageSize(Number(e.target.value))}
          >
            {[25, 50, 100].map((size) => (
              <option key={size} value={size}>{size} / page</option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}
