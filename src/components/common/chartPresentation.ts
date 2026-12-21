import type { CSSProperties } from 'react';

/** Presentation only. Scales, series values, and scientific calculations stay with callers. */
export const chartTick = { fill: 'var(--muted)', fontSize: 11 };
export const chartTooltip: CSSProperties = {
  background: 'var(--surface)',
  border: '1px solid var(--line)',
  borderRadius: 'var(--radius-control)',
  color: 'var(--ink)',
  fontVariantNumeric: 'tabular-nums',
};
export const chartTooltipText: CSSProperties = { color: 'var(--ink)' };
