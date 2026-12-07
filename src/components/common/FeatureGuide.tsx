import React, { useState } from 'react';

export function FeatureGuide({ title, children }: React.PropsWithChildren<{ title: string }>) {
  return <aside aria-label={title} className="rounded-xl border border-blue-100 bg-blue-50/70 px-4 py-3 text-sm leading-relaxed text-slate-700">
    <p className="mb-1 font-semibold text-slate-900">{title}</p>{children}
  </aside>;
}

export function EvidenceDetails({ title, value }: { title: string; value: unknown }) {
  const [notice, setNotice] = useState('');
  const text = typeof value === 'string' ? value : JSON.stringify(value, null, 2);
  const concise = text != null && text.length > 40 && /hash|sha-?256|digest|signature|nonce|identifier|record id/i.test(title)
    ? `${text.slice(0, 14)}…${text.slice(-8)}`
    : text;
  return <details className="min-w-0 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
    <summary>{title}</summary>
    {text == null ? <p className="mt-2 text-slate-600">Not available.</p> : <>
      <pre className="mt-2 max-h-72 whitespace-pre-wrap [overflow-wrap:anywhere] font-mono text-xs">{concise}</pre>
      <button type="button" className="text-link" onClick={async () => {
        try { await navigator.clipboard.writeText(text); setNotice('Copied.'); }
        catch { setNotice('Clipboard unavailable. Select and copy the text above.'); }
      }}>Copy {title.toLowerCase()}</button>
      <span role="status" className="ml-2 text-xs text-slate-600">{notice}</span>
    </>}
  </details>;
}
