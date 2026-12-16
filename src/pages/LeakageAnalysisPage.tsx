import { useSearchParams } from 'react-router-dom';
import { detectors } from '../components/common/IntelligenceCharts';
import { DatasetWorkflowNav } from '../components/dataset/DatasetWorkflowNav';
import React from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Wrench } from 'lucide-react';
import { PersistedFindingsBrowser } from '../components/leakage/PersistedFindingsBrowser';
import { getDatasetWorkflowPath } from '../services/datasetNavigation';

export const LeakageAnalysisPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [query] = useSearchParams();
  const type = detectors.find(([key]) => key === query.get('findingType'))?.[0];
  const status = query.get('status') === 'open' ? 'open' : undefined;
  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-mono font-semibold uppercase tracking-wider text-blue-700">
            DataLeakGuard Core
          </span>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">
            Findings
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Search and review persisted backend findings. Current-run detector results are shown separately on the analysis page.
          </p>
        </div>
        {id && (
          <button
            type="button"
            onClick={() => navigate(getDatasetWorkflowPath('repair', id))}
            className="flex items-center gap-2 self-start rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white shadow-xs transition-colors hover:bg-blue-800 sm:self-auto button-primary"
          >
            <Wrench className="h-4 w-4" />
            <span>Proceed to Repair &amp; Quarantine</span>
          </button>
        )}
      </header>
      {id && <DatasetWorkflowNav datasetId={id} current="findings" />}
      <details className="panel">
        <summary>What the five checks look for</summary>
        <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
          <div><dt className="font-semibold">Duplicates</dt><dd>Identical records can overrepresent an example.</dd></div>
          <div><dt className="font-semibold">Entity overlap</dt><dd>The same person or entity appears in different splits.</dd></div>
          <div><dt className="font-semibold">Target leakage</dt><dd>A feature may reveal the answer the model should predict. A near match is a review signal, not an exact copy.</dd></div>
          <div><dt className="font-semibold">Temporal leakage</dt><dd>Later information can influence a test intended to represent the future.</dd></div>
          <div><dt className="font-semibold">Train/test contamination</dt><dd>Examples can be shared across splits based on the configured comparison fields.</dd></div>
        </dl>
      </details>
      {id ? (
        <PersistedFindingsBrowser key={`${id}:${type}:${status}`} datasetId={id} initialType={type} initialStatus={status} />
      ) : (
        <p role="alert" className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
          Select a dataset to view its persisted findings.
        </p>
      )}
    </div>
  );
};
