import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { renderToStaticMarkup } from 'react-dom/server';
import { ConfirmModal } from './ConfirmModal';
import { EmptyState } from './EmptyState';
import { TableSkeleton } from './LoadingSkeleton';
import { TableRegion } from './TableRegion';
import { WorkspaceThemeProvider, useWorkspaceTheme } from '../../context/WorkspaceTheme';

test('confirmation describes the operation and separates cancellation from the destructive action', () => {
  const props = { title: 'Delete report?', message: 'Remove the saved report.', isDestructive: true, onCancel() {}, onConfirm() {} };
  assert.equal(renderToStaticMarkup(<ConfirmModal {...props} isOpen={false} />), '');
  const markup = renderToStaticMarkup(<ConfirmModal {...props} isOpen />);
  const [, heading, description] = /<dialog[^>]*aria-labelledby="([^"]+)" aria-describedby="([^"]+)"/.exec(markup) ?? [];
  assert.ok(heading && description);
  assert.ok(markup.includes(`id="${heading}"`));
  assert.ok(markup.includes(`id="${description}"`));
  assert.match(markup, /<button type="button" autofocus="" class="button-secondary">Cancel<\/button>/i);
  assert.match(markup, /<button type="button" class="button-danger">Confirm<\/button>/);
});

test('named table regions retain the underlying table and render arbitrary labels as text', () => {
  const markup = renderToStaticMarkup(
    <TableRegion label="Reference & holdout">
      <table><caption>Résumé</caption><tbody><tr><td>{'<custom label>'}</td><td>{0}</td><td>Unavailable</td></tr></tbody></table>
    </TableRegion>
  );
  assert.match(markup, /role="region" aria-label="Reference &amp; holdout" tabindex="0"/i);
  assert.match(markup, /<td>&lt;custom label&gt;<\/td><td>0<\/td><td>Unavailable<\/td>/);
});

test('loading and empty states announce or describe different conditions', () => {
  assert.match(renderToStaticMarkup(<TableSkeleton rows={1} />), /role="status".*Loading table…/);
  const markup = renderToStaticMarkup(<EmptyState title="No reports" description="Generate a report to get started." />);
  assert.match(markup, /No reports/);
  assert.doesNotMatch(markup, /<button/);
});

test('application theme defaults to light when storage is unavailable', () => {
  function ThemeReading() { return <p>{useWorkspaceTheme().theme}</p>; }
  const markup = renderToStaticMarkup(<WorkspaceThemeProvider><ThemeReading /></WorkspaceThemeProvider>);
  assert.match(markup, /data-workspace-theme="light"><p>light<\/p>/);
});

function contrast(a: string, b: string) {
  const luminance = (hex: string) => hex.match(/\w{2}/g)!.map(part => parseInt(part, 16) / 255)
    .map(part => part <= .04045 ? part / 12.92 : ((part + .055) / 1.055) ** 2.4)
    .reduce((result, channel, index) => result + channel * [.2126, .7152, .0722][index], 0);
  const [lighter, darker] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (lighter + .05) / (darker + .05);
}

test('core text, primary controls and field outlines meet contrast thresholds in both token palettes', () => {
  for (const [file, selector] of [
    ['../../index.css', ':root'],
    ['../../layouts/workspace.css', '.workspace-theme[data-workspace-theme="dark"]'],
  ]) {
    const css = readFileSync(new URL(file, import.meta.url), 'utf8');
    const declarations = css.split(`${selector} {`)[1]?.split('}')[0] ?? '';
    const color = (name: string) => {
      const value = new RegExp(`--${name}: #([0-9a-f]+);`).exec(declarations)?.[1];
      assert.ok(value, `${selector}: ${name} must be defined`);
      return value.length === 3 ? [...value].map(char => char.repeat(2)).join('') : value;
    };
    for (const [fg, bg, minimum] of [
      ['ink', 'surface', 4.5],
      ['muted', 'canvas', 4.5],
      ['muted', 'surface-soft', 4.5],
      ['on-brand', 'brand', 4.5],
      ['brand', 'surface', 3],
      ['input-border', 'surface', 3],
    ] as const) assert.ok(contrast(color(fg), color(bg)) >= minimum, `${selector}: ${fg} vs. ${bg}`);
  }
});
