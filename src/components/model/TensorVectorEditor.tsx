import { useState } from 'react';
import type { ModelVector, ModelTensor } from '../../services/api';

type TensorRow = { name: string; dtype: ModelTensor['dtype']; shape: string; values: string };
type VectorRow = { id: string; inputs: TensorRow[] };

const emptyTensor = (): TensorRow => ({ name: '', dtype: 'float32', shape: '', values: '' });
const emptyVector = (): VectorRow => ({ id: '', inputs: [emptyTensor()] });

export function parseTensorVectors(text: string): ModelVector[] {
  const parsed = JSON.parse(text) as { vectors?: unknown };
  if (!Array.isArray(parsed?.vectors) || !parsed.vectors.length) throw new Error('Enter at least one model input vector.');
  return parsed.vectors as ModelVector[];
}

export function parseEntryList(text: string, label = 'Tensor entries'): unknown[] {
  if (!text.trim()) return [];
  try {
    const parsed: unknown = JSON.parse(text);
    if (Array.isArray(parsed)) return parsed;
  } catch {
    // The structured editor also accepts comma-separated entries; JSON remains
    // available in Advanced mode for nested or otherwise complex values.
  }
  const values = text.split(',').map(value => value.trim());
  if (!values.length || values.some(value => !value)) throw new Error(`${label} contains an empty entry.`);
  return values.map(value => {
    if (value === 'true') return true;
    if (value === 'false') return false;
    const number = Number(value);
    if (!Number.isFinite(number)) throw new Error(`${label} entries must be finite numbers or booleans.`);
    return number;
  });
}

export function tensorEditorSummary(shapeText: string, valuesText: string) {
  try {
    const shape = parseEntryList(shapeText, 'Dimensions');
    if (shape.length > 8 || !shape.every(size => Number.isSafeInteger(size) && Number(size) >= 1 && Number(size) <= 65_536)) return null;
    const count = shape.reduce<number>((total, size) => total * Number(size), 1);
    if (!Number.isSafeInteger(count) || count > 65_536) return null;
    let entered: number | null = null;
    try { entered = parseEntryList(valuesText, 'Values').length; } catch { /* Shape remains useful while values are incomplete. */ }
    return { shape: shape.map(Number), count, entered, cellEditorAvailable: shape.length <= 2 && count <= 64 };
  } catch {
    return null;
  }
}

export function TensorVectorEditor({
  onChange,
  label = 'Model inputs',
}: {
  onChange: (vectors: ModelVector[] | null) => void;
  label?: string;
}) {
  const [vectors, setVectors] = useState<VectorRow[]>([emptyVector()]);
  const [jsonMode, setJsonMode] = useState(false);
  const [json, setJson] = useState('{"vectors":[]}');
  const [error, setError] = useState('');

  const update = (next: VectorRow[]) => {
    setVectors(next);
    setError('');
    try {
      const built: ModelVector[] = next.map((vector) => {
        if (!vector.id.trim()) throw new Error('Enter a vector ID for each input set.');
        if (!vector.inputs.length) throw new Error('Each vector needs at least one tensor.');
        const inputs = Object.fromEntries(vector.inputs.map((tensor) => {
          if (!tensor.name.trim()) throw new Error('Enter a name for each tensor.');
          let shape: unknown;
          let values: unknown;
          try { shape = parseEntryList(tensor.shape, `Dimensions for ${tensor.name}`); } catch (cause) { throw new Error(cause instanceof Error ? cause.message : `Enter dimensions for ${tensor.name}.`); }
          try { values = parseEntryList(tensor.values, `Values for ${tensor.name}`); } catch (cause) { throw new Error(cause instanceof Error ? cause.message : `Enter values for ${tensor.name}.`); }
          if (!Array.isArray(shape) || shape.length > 8 || !shape.every((size) => Number.isSafeInteger(size) && size >= 1 && size <= 65_536)) throw new Error(`Shape for ${tensor.name} must contain up to 8 positive integer dimensions.`);
          if (!Array.isArray(values) || !values.every((item) => typeof item === 'boolean' || (typeof item === 'number' && Number.isFinite(item)))) throw new Error(`Values for ${tensor.name} must be finite numbers or booleans.`);
          const requiredValues = shape.reduce<number>((length, size) => length * size, 1);
          if (!Number.isSafeInteger(requiredValues) || requiredValues > 65_536) throw new Error(`Tensor ${tensor.name} exceeds the supported 65,536 value limit.`);
          if (values.length !== requiredValues) throw new Error(`Shape requires ${requiredValues} values, but ${values.length} were entered for ${tensor.name}.`);
          if (values.length > 65_536) throw new Error(`Tensor ${tensor.name} exceeds the supported value limit.`);
          if (tensor.dtype === 'bool' ? !values.every((item) => typeof item === 'boolean') : !values.every((item) => typeof item === 'number' && (tensor.dtype.startsWith('float') || Number.isInteger(item)))) throw new Error(`Values do not match the ${tensor.dtype} type for ${tensor.name}.`);
          return [tensor.name.trim(), { dtype: tensor.dtype, shape, values }];
        }));
        if (Object.keys(inputs).length !== vector.inputs.length) throw new Error('Tensor names must be unique within a vector.');
        return { id: vector.id.trim(), inputs };
      });
      if (built.length > 8 || built.some((vector) => Object.keys(vector.inputs).length > 8)) throw new Error('A request supports up to 8 input sets and 8 tensors per set.');
      if (new Set(built.map((vector) => vector.id)).size !== built.length) throw new Error('Vector IDs must be unique.');
      onChange(built);
    } catch (cause) {
      onChange(null);
      setError(cause instanceof Error ? cause.message : 'Check the model inputs.');
    }
  };

  const editVector = (index: number, patch: Partial<VectorRow>) =>
    update(vectors.map((vector, i) => i === index ? { ...vector, ...patch } : vector));
  const editTensor = (vectorIndex: number, tensorIndex: number, patch: Partial<TensorRow>) => {
    const inputs = vectors[vectorIndex].inputs.map((row, index) => index === tensorIndex ? { ...row, ...patch } : row);
    editVector(vectorIndex, { inputs });
  };
  const updateCell = (vectorIndex: number, tensorIndex: number, cellIndex: number, value: string) => {
    const tensor = vectors[vectorIndex].inputs[tensorIndex];
    let cells: string[];
    try {
      cells = parseEntryList(tensor.values, 'Values').map(String);
    } catch {
      cells = tensor.values.split(',').map(cell => cell.trim());
    }
    while (cells.length <= cellIndex) cells.push('');
    cells[cellIndex] = value;
    editTensor(vectorIndex, tensorIndex, { values: cells.join(', ') });
  };

  return <section className="space-y-3" aria-label={label}>
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h3 className="font-semibold">{label}</h3>
      <div role="group" aria-label="Input editor format" className="flex gap-2">
        <button type="button" className={!jsonMode ? 'button-primary' : 'button-secondary'} aria-pressed={!jsonMode} onClick={() => { setJsonMode(false); update(vectors); }}>Input fields</button>
        <button type="button" className={jsonMode ? 'button-primary' : 'button-secondary'} aria-pressed={jsonMode} onClick={() => setJsonMode(true)}>Raw JSON</button>
      </div>
    </div>
    {jsonMode ? <label className="block text-sm">Tensor vectors JSON
      <textarea className="mt-1 min-h-40 w-full rounded-lg border p-3 font-mono text-sm" value={json} onChange={(event) => {
        setJson(event.target.value);
        try { onChange(parseTensorVectors(event.target.value)); setError(''); }
        catch (cause) { onChange(null); setError(cause instanceof Error ? cause.message : 'Enter valid vector JSON.'); }
      }} />
    </label> : <div className="space-y-3">
      {vectors.map((vector, vectorIndex) => <fieldset key={vectorIndex} className="space-y-3 rounded-lg border border-slate-200 p-3">
        <legend className="px-1 text-sm font-semibold">Input set {vectorIndex + 1}</legend>
        <label className="block text-sm">Vector ID
          <input className="mt-1 w-full rounded-lg border p-2" value={vector.id} onChange={(event) => editVector(vectorIndex, { id: event.target.value })} />
        </label>
        {vector.inputs.map((tensor, tensorIndex) => <div key={tensorIndex} className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm">Tensor name<input className="mt-1 w-full rounded-lg border p-2" value={tensor.name} onChange={(event) => {
            const inputs = vector.inputs.map((row, i) => i === tensorIndex ? { ...row, name: event.target.value } : row);
            editVector(vectorIndex, { inputs });
          }} /></label>
          <label className="block text-sm">Data type<select className="mt-1 w-full rounded-lg border p-2" value={tensor.dtype} onChange={(event) => {
            const inputs = vector.inputs.map((row, i) => i === tensorIndex ? { ...row, dtype: event.target.value as TensorRow['dtype'] } : row);
            editVector(vectorIndex, { inputs });
          }}>{(['float32', 'float64', 'int32', 'int64', 'bool'] as const).map((type) => <option key={type}>{type}</option>)}</select></label>
          <label className="block text-sm">Dimensions<input aria-label={`Dimensions for ${tensor.name || `tensor ${tensorIndex + 1}`}`} className="mt-1 w-full rounded-lg border p-2" placeholder="e.g. 1, 4" value={tensor.shape} onChange={(event) => editTensor(vectorIndex, tensorIndex, { shape: event.target.value })} /></label>
          <label className="block text-sm">Values<textarea aria-label={`Values for ${tensor.name || `tensor ${tensorIndex + 1}`}`} className="mt-1 min-h-20 w-full rounded-lg border p-2" placeholder="e.g. 0.2, -1.5, 3" value={tensor.values} onChange={(event) => editTensor(vectorIndex, tensorIndex, { values: event.target.value })} /></label>
          {(() => {
            const summary = tensorEditorSummary(tensor.shape, tensor.values);
            if (!summary) return null;
            const dimensions = summary.shape;
            const updateDimensions = (next: number[]) => editTensor(vectorIndex, tensorIndex, { shape: next.join(', ') });
            let cells: unknown[] = [];
            try {
              cells = tensor.values.trim().startsWith('[')
                ? parseEntryList(tensor.values, 'Values')
                : tensor.values.split(',').map(value => value.trim());
            } catch { /* Keep the bulk editor usable while a cell is being edited. */ }
            return <div className="sm:col-span-2 space-y-2 rounded-lg bg-[var(--surface-soft)] p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold">Shape [{dimensions.join(', ')}] · {summary.count} required values · {summary.entered ?? 'Invalid'} entered</span>
                {dimensions.length < 2 && <button type="button" className="text-xs text-[var(--accent-ink)]" onClick={() => updateDimensions([...dimensions, 1])}>Add dimension</button>}
              </div>
              {dimensions.length > 0 && <div className="flex flex-wrap gap-2">
                {dimensions.map((dimension, axis) => <label key={axis} className="flex items-center gap-1 text-xs text-slate-600">Axis {axis + 1}
                  <input type="number" min={1} max={65_536} step={1} value={dimension} aria-label={`Dimension ${axis + 1} for ${tensor.name || `tensor ${tensorIndex + 1}`}`} className="w-20 rounded border border-[var(--line)] bg-[var(--surface)] px-2 py-1 text-[var(--ink)]" onChange={event => {
                    const nextValue = Number(event.target.value);
                    if (Number.isSafeInteger(nextValue) && nextValue >= 1 && nextValue <= 65_536) updateDimensions(dimensions.map((item, index) => index === axis ? nextValue : item));
                  }} />
                  <button type="button" aria-label={`Remove dimension ${axis + 1}`} className="px-1 text-[var(--accent-ink)]" onClick={() => updateDimensions(dimensions.filter((_, index) => index !== axis))}>×</button>
                </label>)}
              </div>}
              {summary.cellEditorAvailable && <div aria-label={`Tensor cells for ${tensor.name || `tensor ${tensorIndex + 1}`}`} className={dimensions.length === 2 ? 'grid max-w-xl gap-2' : 'flex flex-wrap gap-2'} style={dimensions.length === 2 ? { gridTemplateColumns: `repeat(${Math.max(1, Math.min(dimensions[1], 8))}, minmax(3rem, 1fr))` } : undefined}>
                {Array.from({ length: summary.count }, (_, cellIndex) => <label key={cellIndex} className="grid gap-1 text-[10px] text-slate-500">
                  {dimensions.length === 2 ? `r${Math.floor(cellIndex / Math.max(1, dimensions[1])) + 1} c${cellIndex % Math.max(1, dimensions[1]) + 1}` : `Value ${cellIndex + 1}`}
                  {tensor.dtype === 'bool' ? <select aria-label={`Value ${cellIndex + 1}`} className="rounded border border-[var(--line)] bg-[var(--surface)] p-1 text-[var(--ink)]" value={String(cells[cellIndex] ?? '')} onChange={event => updateCell(vectorIndex, tensorIndex, cellIndex, event.target.value)}><option value="">—</option><option value="true">true</option><option value="false">false</option></select> : <input type="text" inputMode="decimal" aria-label={`Value ${cellIndex + 1}`} className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-1.5 text-[var(--ink)]" value={String(cells[cellIndex] ?? '')} onChange={event => updateCell(vectorIndex, tensorIndex, cellIndex, event.target.value)} />}
                </label>)}
              </div>}
            </div>;
          })()}
          {vector.inputs.length > 1 && <button type="button" className="text-link sm:col-span-2" onClick={() => editVector(vectorIndex, { inputs: vector.inputs.filter((_, i) => i !== tensorIndex) })}>Remove tensor</button>}
        </div>)}
        {vector.inputs.length < 8 && <button type="button" className="button-secondary" onClick={() => editVector(vectorIndex, { inputs: [...vector.inputs, emptyTensor()] })}>Add tensor</button>}
        {vectors.length > 1 && <button type="button" className="ml-3 text-link text-rose-700" onClick={() => update(vectors.filter((_, i) => i !== vectorIndex))}>Remove input set</button>}
      </fieldset>)}
      {vectors.length < 8 && <button type="button" className="button-secondary" onClick={() => update([...vectors, emptyVector()])}>Add input set</button>}
    </div>}
    <p className="text-xs text-slate-600">Enter the exact model tensor names and data types. Separate dimensions and values with commas; the shape must match the number of values. Advanced JSON remains available for complex inputs.</p>
    {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
  </section>;
}
