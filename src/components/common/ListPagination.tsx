import { useState } from 'react';

export function parseRecordedTime(value?: string | null): Date | null {
  if (!value) return null;
  const text = value.trim();
  // Operational API timestamps are UTC when SQLite omits the offset.
  const iso = text.replace(/^(\d{4}-\d{2}-\d{2}) /, '$1T');
  const naive = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?$/.test(iso);
  const date = new Date(naive ? `${iso}Z` : iso);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatDateTime(value?: string | null): string {
  if (!value) return 'Not recorded';
  const date = parseRecordedTime(value);
  return !date ? 'Invalid timestamp' : date.toLocaleString(undefined, {
    year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
  });
}

export function shortIdentifier(value: string, length = 12): string {
  return value.length > length ? `${value.slice(0, length)}…` : value;
}

export function CopyableId({ value, keepOpen }: { value: string; keepOpen?: boolean }) {
  const [copied, setCopied] = useState(false);
  return <button type="button" data-keep-open={keepOpen || undefined} className="font-mono text-xs text-blue-800 hover:underline" title={`Copy full ID ${value}`} aria-label={`Copy full ID ${value}`}
    onClick={async () => {
      try { await navigator.clipboard.writeText(value); setCopied(true); window.setTimeout(() => setCopied(false), 1500); }
      catch { setCopied(false); }
    }}>
    {copied ? 'Copied' : shortIdentifier(value)}
  </button>;
}

export function ListPagination({ page, pages, total, onPage }: {
  page: number; pages: number; total: number; onPage: (page: number) => void;
}) {
  if (pages <= 1) return null;
  return <nav className="flex items-center justify-between gap-3 border-t border-slate-200 px-4 py-3 text-sm" aria-label="List pagination">
    <span className="text-slate-600">{total.toLocaleString()} records · Page {page} of {pages}</span>
    <div className="flex gap-2">
      <button type="button" className="button-secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <button type="button" className="button-secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </div>
  </nav>;
}
