import { useId, useState, type ReactNode } from 'react';

export function WorkspaceViews({ label, views, activeView, onChange }: { label: string; views: Array<{ title: string; content: ReactNode }>; activeView?: number; onChange?: (index: number) => void }) {
  const [localView, setLocalView] = useState(0);
  const active = activeView ?? localView;
  const id = useId();
  return <div className="min-w-0 space-y-5">
    <div role="group" aria-label={label} className="flex flex-wrap gap-x-1 border-b border-slate-200">
      {views.map(({title}, index) => <button key={title} type="button" aria-pressed={index === active} aria-controls={`${id}-${index}`} onClick={() => { if (activeView === undefined) setLocalView(index); onChange?.(index); }} className="workspace-tab">{title}</button>)}
    </div>
    {views.map(({title, content}, index) => <div key={title} id={`${id}-${index}`} hidden={index !== active}><div className="min-w-0 space-y-5">{content}</div></div>)}
  </div>;
}
