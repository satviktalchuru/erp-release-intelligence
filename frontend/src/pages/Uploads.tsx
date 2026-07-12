import { useCallback, useEffect, useRef, useState } from 'react';
import { api, Upload } from '../api/client';
import { useToast } from '../components/Toast';
import { EmptyState, Panel, StatusBadge, Table, Td, formatBytes, formatDate } from '../components/ui';

export default function Uploads() {
  const toast = useToast();
  const [uploads, setUploads] = useState<Upload[]>([]);
  const [dragging, setDragging] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const fileInput = useRef<HTMLInputElement>(null);

  const refresh = useCallback(() => {
    api.uploads().then(setUploads).catch(() => {});
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 4000);
    return () => clearInterval(interval);
  }, [refresh]);

  const handleFiles = async (files: FileList | null) => {
    if (!files) return;
    for (const file of Array.from(files)) {
      try {
        const result = await api.uploadFile(file);
        if (result.status === 'skipped duplicate') {
          toast(`${file.name}: duplicate checksum, skipped`, 'info');
        } else {
          toast(`${file.name}: uploaded`, 'success');
        }
      } catch (e) {
        toast(`${file.name}: ${(e as Error).message}`, 'error');
      }
    }
    refresh();
  };

  const process = async (id: number) => {
    try {
      await api.processUpload(id);
      toast(`Upload ${id} queued for processing`, 'success');
      refresh();
    } catch (e) {
      toast((e as Error).message, 'error');
    }
  };

  const remove = async (id: number) => {
    try {
      await api.deleteUpload(id);
      toast(`Upload ${id} deleted`, 'success');
      setConfirmDelete(null);
      refresh();
    } catch (e) {
      toast((e as Error).message, 'error');
    }
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`flex flex-col items-center justify-center rounded-md border-2 border-dashed px-4 py-8 transition-colors ${
          dragging ? 'border-accent bg-accent-soft' : 'border-neutral-300 bg-white'
        }`}
      >
        <p className="text-sm text-neutral-600">Drag and drop ERP release note PDFs here</p>
        <button
          onClick={() => fileInput.current?.click()}
          className="mt-2 rounded border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium hover:border-accent hover:text-accent"
        >
          Choose PDF files
        </button>
        <input
          ref={fileInput}
          type="file"
          accept="application/pdf"
          multiple
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={async () => {
            try {
              const { queued } = await api.processAll();
              toast(queued.length ? `Queued ${queued.length} upload(s)` : 'Nothing pending to process', 'success');
              refresh();
            } catch (e) {
              toast((e as Error).message, 'error');
            }
          }}
          className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white"
        >
          Process all pending
        </button>
        {selected.size > 0 && (
          <div className="flex items-center gap-2 rounded border border-neutral-200 bg-white px-2 py-1">
            <span className="text-[11px] text-neutral-500">{selected.size} selected</span>
            <button
              onClick={async () => {
                for (const id of selected) await api.processUpload(id).catch(() => {});
                setSelected(new Set());
                toast('Selected uploads queued', 'success');
                refresh();
              }}
              className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] font-medium hover:border-accent hover:text-accent"
            >
              Process selected
            </button>
            <button onClick={() => setSelected(new Set())} className="text-[11px] text-neutral-400 underline">
              Clear
            </button>
          </div>
        )}
      </div>

      <Panel title="Landing zone">
        {uploads.length === 0 ? (
          <EmptyState message="No uploads yet. Add a PDF above." />
        ) : (
          <Table
            headers={[
              '',
              'File',
              'Vendor',
              'Release',
              'Uploaded',
              'Size',
              'Pages',
              'SHA-256',
              'Status',
              'Last processed',
              'Actions',
            ]}
          >
            {uploads.map((u) => (
              <tr key={u.id}>
                <Td>
                  <input
                    type="checkbox"
                    checked={selected.has(u.id)}
                    onChange={(e) => {
                      const next = new Set(selected);
                      if (e.target.checked) next.add(u.id);
                      else next.delete(u.id);
                      setSelected(next);
                    }}
                  />
                </Td>
                <Td className="max-w-48 truncate font-medium">{u.file_name}</Td>
                <Td>{u.vendor_name ?? '—'}</Td>
                <Td>{u.release_version ?? '—'}</Td>
                <Td className="whitespace-nowrap text-neutral-500">{formatDate(u.uploaded_at)}</Td>
                <Td className="whitespace-nowrap">{formatBytes(u.file_size)}</Td>
                <Td>{u.page_count ?? '—'}</Td>
                <Td className="font-mono text-[11px] text-neutral-400">{u.checksum.slice(0, 12)}…</Td>
                <Td><StatusBadge value={u.status} /></Td>
                <Td className="whitespace-nowrap text-neutral-500">{formatDate(u.last_processed_at)}</Td>
                <Td>
                  <div className="flex gap-1.5 whitespace-nowrap">
                    <button
                      onClick={() => process(u.id)}
                      disabled={u.status === 'processing' || u.status === 'queued'}
                      className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] font-medium hover:border-accent hover:text-accent disabled:opacity-40"
                    >
                      {u.status === 'completed' || u.status === 'failed' ? 'Reprocess' : 'Process now'}
                    </button>
                    {confirmDelete === u.id ? (
                      <>
                        <button onClick={() => remove(u.id)} className="rounded border border-red-300 bg-red-50 px-2 py-0.5 text-[11px] font-medium text-red-700">
                          Confirm
                        </button>
                        <button onClick={() => setConfirmDelete(null)} className="rounded border border-neutral-300 px-2 py-0.5 text-[11px]">
                          Cancel
                        </button>
                      </>
                    ) : (
                      <button
                        onClick={() => setConfirmDelete(u.id)}
                        className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] text-neutral-500 hover:border-red-300 hover:text-red-600"
                      >
                        Delete
                      </button>
                    )}
                  </div>
                </Td>
              </tr>
            ))}
          </Table>
        )}
      </Panel>
    </div>
  );
}
