import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { WorkspaceViews } from './WorkspaceViews';

test('controlled workspace view selects its active panel and retains inactive form state in the tree', () => {
  const html = renderToStaticMarkup(<WorkspaceViews
    label="Test workspace"
    activeView={1}
    views={[
      { title: 'Setup', content: <input aria-label="Saved draft" value="draft" readOnly /> },
      { title: 'History', content: <p>Saved events</p> },
    ]}
  />);
  assert.match(html, /aria-pressed="false"[^>]*>Setup/);
  assert.match(html, /aria-pressed="true"[^>]*>History/);
  assert.match(html, /hidden=""><div[^>]*><input aria-label="Saved draft"[^>]*value="draft/);
  assert.match(html, /Saved events/);
});
