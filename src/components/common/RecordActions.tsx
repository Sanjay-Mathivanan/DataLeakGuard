import { useId, useRef, type ReactNode } from 'react';
import { Ellipsis } from 'lucide-react';

export function RecordActions({ label, children }: { label: string; children: ReactNode }) {
  const id = useId();
  const panel = useRef<HTMLDivElement>(null);
  return <>
    <button type="button" className="button-secondary record-action-trigger" aria-label={label} title={label} popoverTarget={id}
      onClick={(event) => {
        const anchor = event.currentTarget.getBoundingClientRect();
        const menu = panel.current;
        if (!menu) return;
        menu.style.top = anchor.bottom + 260 > window.innerHeight ? 'auto' : `${anchor.bottom + 4}px`;
        menu.style.bottom = menu.style.top === 'auto' ? `${window.innerHeight - anchor.top + 4}px` : 'auto';
        menu.style.right = `${Math.max(8, window.innerWidth - anchor.right)}px`;
      }}><Ellipsis size={18} aria-hidden="true" /></button>
    <div id={id} ref={panel} popover="auto" className="data-record-actions" role="group" aria-label={label}
      onClick={(event) => {
        if ((event.target as HTMLElement).closest('a,button:not([data-keep-open])')) panel.current?.hidePopover();
      }}>{children}</div>
  </>;
}
