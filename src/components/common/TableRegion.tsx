import type { ReactNode } from 'react';

/** Keep wide evidence keyboard-scrollable without changing its table semantics. */
export function TableRegion({ label, className = '', children }: {
  label: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={`workspace-table-region ${className}`} role="region" aria-label={label} tabIndex={0}>
      {children}
    </div>
  );
}
