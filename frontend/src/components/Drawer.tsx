import { ReactNode, useEffect } from 'react';

interface DrawerProps {
  open: boolean;
  title: string;
  onClose: () => void;
  onPrev?: () => void;
  onNext?: () => void;
  children: ReactNode;
}

export default function Drawer({ open, title, onClose, onPrev, onNext, children }: DrawerProps) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') return;
      if (e.key === 'Escape') onClose();
      if (e.key === 'ArrowLeft') onPrev?.();
      if (e.key === 'ArrowRight') onNext?.();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose, onPrev, onNext]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-40" onClick={onClose}>
      <div className="absolute inset-0 bg-neutral-900/10" />
      <aside
        onClick={(e) => e.stopPropagation()}
        className="absolute right-0 top-0 flex h-full w-[480px] max-w-[90vw] flex-col border-l border-neutral-200 bg-white shadow-xl"
      >
        <header className="flex items-center gap-2 border-b border-neutral-200 px-4 py-2.5">
          <h2 className="mr-auto truncate text-sm font-semibold">{title}</h2>
          {onPrev && (
            <button onClick={onPrev} title="Previous (←)" className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] hover:border-accent hover:text-accent">
              ←
            </button>
          )}
          {onNext && (
            <button onClick={onNext} title="Next (→)" className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] hover:border-accent hover:text-accent">
              →
            </button>
          )}
          <button onClick={onClose} title="Close (Esc)" className="rounded border border-neutral-300 px-2 py-0.5 text-[11px] hover:border-red-300 hover:text-red-600">
            ✕
          </button>
        </header>
        <div className="flex-1 overflow-y-auto p-4">{children}</div>
      </aside>
    </div>
  );
}
