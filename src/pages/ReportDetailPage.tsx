import { TableRegion } from '../components/common/TableRegion';
import { WorkspaceViews } from '../components/common/WorkspaceViews';
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  FileText,
  Download,
  ArrowLeft,
  Printer,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Info,
  CheckCircle2,
  Lock,
  Layers,
  Calendar
} from 'lucide-react';
import { AssuranceReport } from '../types';
import { downloadReport, getReportById } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { SeverityBadge } from '../components/common/SeverityBadge';
import { CardSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { formatDateTime, CopyableId } from '../components/common/ListPagination';

export const ReportDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { success, error } = useToast();

  const [report, setReport] = useState<AssuranceReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    async function load() {
      if (!id) return;
      try {
        const found = await getReportById(id);
        setReport(found);
      } catch (loadFailure) {
        setLoadError(loadFailure instanceof Error ? loadFailure.message : 'Could not load the persisted report.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id]);

  const handleDownload = async (format: 'pdf' | 'csv' | 'json' | 'html') => {
    if (!id) return;
    try {
      await downloadReport(id, format);
      success('Report Downloaded', `The persisted report was downloaded as ${format.toUpperCase()}.`);
    } catch (downloadError) {
      error('Download Error', downloadError instanceof Error ? downloadError.message : 'Could not download report.');
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 max-w-4xl mx-auto">
        <CardSkeleton />
        <CardSkeleton />
      </div>
    );
  }

  if (loadError) {
    return (
      <div role="alert" className="p-8 text-center bg-rose-50 rounded-xl border border-rose-200 text-rose-800">
        <p>{loadError}</p>
        <button
          onClick={() => navigate('/reports')}
          className="mt-4 px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors button-primary"
        >
          Return to Reports
        </button>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="p-8 text-center bg-white rounded-xl border border-slate-200 shadow-xs">
        <p className="text-slate-600">Report not found.</p>
        <button
          onClick={() => navigate('/reports')}
          className="mt-4 px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors shadow-xs button-primary"
        >
          Return to Reports
        </button>
      </div>
    );
  }

  const impactLabels: Record<string, string> = {
    findings_total: 'Persisted findings',
    findings_open: 'Open findings',
    findings_high_severity: 'High-severity findings',
    operations_total: 'Persisted operations',
    operations_completed: 'Completed operations',
    affected_rows: 'Affected rows',
  };
  const snapshot = report.persistedContent?.snapshot ?? {};
  const datasetReports = Array.isArray(snapshot.dataset_reports)
    ? snapshot.dataset_reports.filter(
      (value): value is Record<string, unknown> => (
        value !== null && typeof value === 'object' && !Array.isArray(value)
      )
    )
    : [];
  const asRecord = (value: unknown): Record<string, unknown> => (
    value !== null && typeof value === 'object' && !Array.isArray(value)
      ? value as Record<string, unknown>
      : {}
  );
  const firstDatasetReport = datasetReports[0] ?? {};
  const phaseEvidence = asRecord(firstDatasetReport.phase7_evidence);
  const impactAnalysis = asRecord(phaseEvidence.impact_analysis);
  const findingsEvidence = asRecord(impactAnalysis.findings);
  const rowEvidence = asRecord(impactAnalysis.rows);
  const qualityEvidence = asRecord(impactAnalysis.dataset_quality);
  const partitionEvidence = asRecord(impactAnalysis.partition_impact);
  const verificationEvidence = asRecord(phaseEvidence.leakage_verification);
  const reportComparison = asRecord(snapshot.evaluation_comparison);
  const comparisonEvidence = asRecord(reportComparison.comparison);
  const compatibilityEvidence = asRecord(reportComparison.compatibility);
  const matchedEvidence = asRecord(comparisonEvidence.matched_record_comparison);
  const hasSeverityBreakdown = datasetReports.some(datasetReport => {
    const leakage = asRecord(datasetReport.leakage);
    const phase7 = asRecord(datasetReport.phase7_evidence);
    const analysis = asRecord(phase7.impact_analysis);
    const findings = asRecord(analysis.findings);
    const counts = Object.keys(asRecord(leakage.severity_counts)).length
      ? asRecord(leakage.severity_counts)
      : asRecord(findings.by_severity);
    return Object.keys(counts).length > 0;
  });
  const selectedEvaluationReferences = Array.isArray(snapshot.selected_evaluations)
    ? snapshot.selected_evaluations.filter(
      (value): value is Record<string, unknown> => (
        value !== null && typeof value === 'object' && !Array.isArray(value)
      )
    )
    : [];
  const present = (value: unknown): string => {
    if (value === null || value === undefined) return 'Unavailable';
    if (typeof value === 'number') return Number.isFinite(value) ? value.toLocaleString() : 'Unavailable';
    if (typeof value === 'string') return value || 'Unavailable';
    return 'Evidence recorded';
  };
  const evidenceMetric = (label: string, value: unknown) => {
    const metric = asRecord(value);
    const raw = Object.hasOwn(metric, 'value') ? metric.value : value;
    const status = typeof metric.status === 'string'
      ? metric.status.replaceAll('_', ' ')
      : raw === null || raw === undefined ? 'unavailable' : 'recorded';
    const displayed = typeof raw === 'number' && Number.isFinite(raw)
      && /rate|reduction|coverage/i.test(label) && raw >= 0 && raw <= 1
      ? `${(raw * 100).toFixed(1)}%`
      : present(raw);
    return (
      <div key={label} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
        <span className="block text-[10px] uppercase tracking-wide text-[var(--muted)]">{label}</span>
        <span className="mt-1 block break-words text-sm font-semibold text-[var(--ink)]">{displayed}</span>
        <span className="mt-1 block text-[10px] text-[var(--muted)]">{status}</span>
        {typeof metric.reason === 'string' && <span className="mt-1 block text-[10px] text-[var(--muted)]">{metric.reason}</span>}
      </div>
    );
  };
  const persistedSections = [
    ['profiling', 'Dataset profiling'],
    ['analysis', 'Leakage analysis and configuration'],
    ['leakage', 'Persisted leakage findings'],
    ['distribution_analysis', 'Partition distribution analysis'],
    ['remediation', 'Remediation operations'],
    ['post_remediation_verification', 'Post-remediation verification'],
    ['remaining_unresolved_findings', 'Unresolved findings'],
    ['skipped_analyses', 'Skipped analyses'],
    ['limitations_and_recommendations', 'Limitations and recommendations'],
  ] as const;

  return (
    <div className="report-document mx-auto max-w-5xl space-y-6 animate-in fade-in duration-200">
      {/* Top Action Bar */}
      <div className="flex items-center justify-between gap-4 print:hidden">
        <button
          onClick={() => navigate('/reports')}
          className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-900 font-medium transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Reports</span>
        </button>

        <div className="flex items-center gap-2">
          <button type="button" onClick={() => window.print()} className="flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50">
            <Printer className="h-3.5 w-3.5" />Print
          </button>
          {(['pdf', 'csv', 'json', 'html'] as const).map((format) => (
            <button
              key={format}
              onClick={() => void handleDownload(format)}
              className="flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              {format.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Formal Report Document Canvas */}
      <div className="bg-[var(--surface)] text-[var(--ink)] border border-[var(--line)] rounded-2xl p-6 sm:p-10 shadow-xs space-y-8 print:border-none print:bg-white print:text-black">
        {/* Document Header */}
      <div className="border-b border-slate-200 pb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-blue-700 font-mono text-xs uppercase tracking-widest font-bold mb-1">
              <ShieldAlert className="w-4 h-4" />
              <span>DATALEAKGUARD-CV</span>
            </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{report.title || 'Persisted evidence report'}</h1>
          <p className="mt-1 text-xs text-slate-500">Snapshot created {formatDateTime(report.createdAt)} · <CopyableId value={report.id} /></p>
          </div>

          <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-right shrink-0">
             <span className="text-[10px] uppercase font-mono text-slate-500 block">Evidence assessment</span>
            <div className="flex items-center justify-end gap-2 mt-1">
              <span className={`text-sm font-bold font-mono px-2.5 py-0.5 rounded ${
                report.disposition === 'ACCEPT'
                  ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                  : report.disposition === 'QUARANTINE'
                  ? 'bg-rose-50 text-rose-800 border border-rose-200'
                  : 'bg-amber-50 text-amber-800 border border-amber-200'
              }`}>
                {report.disposition}
              </span>
            </div>
             <span className="text-[10px] text-slate-500 font-mono block mt-1">No compliance or risk disposition is assigned by this snapshot</span>
          </div>
        </div>
        <p className="print:hidden rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] px-3 py-2 text-xs text-slate-600">
          This view reflects the report snapshot recorded at creation time. It does not refresh historical measurements from current dataset state.
        </p>

        {/* Target Manifest Overview */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs bg-slate-50 p-4 rounded-xl border border-slate-200">
          <div>
            <span className="text-slate-500 block text-[10px] font-mono uppercase">Dataset in snapshot</span>
            <span className="font-semibold text-slate-900 mt-0.5 block truncate">{report.datasetName}</span>
          </div>
          <div>
            <span className="text-slate-500 block text-[10px] font-mono uppercase">Associated model</span>
            <span className="font-semibold text-slate-900 mt-0.5 block truncate">{report.modelName}</span>
          </div>
          <div>
             <span className="text-slate-500 block text-[10px] font-mono uppercase">Assurance determination</span>
            <span className="font-mono font-bold text-slate-700 mt-0.5 block">{report.projectDefinedRisk}</span>
          </div>
          <div>
            <span className="text-slate-500 block text-[10px] font-mono uppercase">Snapshot scope</span>
            <span className="font-mono font-bold text-slate-700 mt-0.5 block">Historical record</span>
          </div>
        </div>

      <WorkspaceViews label="Report views" views={[
{title: "Assurance evidence", content: <>
        {Object.keys(phaseEvidence).length === 0 ? (
          <section className="state-panel state-neutral">
            This historical report predates versioned Phase 7 evidence. Its stored snapshot is preserved; missing evidence is not reconstructed.
          </section>
        ) : (
          <div className="space-y-5">
            <section className="space-y-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--ink)]">Evidence scope</h2>
              <p className="text-xs text-[var(--muted)]">
                Dataset {present(asRecord(phaseEvidence.scope).dataset_id)} · Analysis snapshot {present(asRecord(phaseEvidence.impact_analysis_reference).analysis_id)} · {present(asRecord(phaseEvidence.impact_analysis_reference).created_at)}
              </p>
              <div className="grid gap-3 sm:grid-cols-2">
                {evidenceMetric('Original artifact SHA-256', asRecord(phaseEvidence.scope).original_artifact && asRecord(asRecord(phaseEvidence.scope).original_artifact).sha256)}
                {evidenceMetric('Selected repaired artifact SHA-256', asRecord(phaseEvidence.scope).selected_repaired_artifact && asRecord(asRecord(phaseEvidence.scope).selected_repaired_artifact).sha256)}
                {evidenceMetric('Selected repair operation', asRecord(phaseEvidence.scope).repair_operation_id)}
                {evidenceMetric('Repair lineage status', asRecord(asRecord(phaseEvidence.scope).repair_lineage).status)}
              </div>
            </section>
            <section className="space-y-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--ink)]">Leakage and remediation</h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {evidenceMetric('Persisted findings', findingsEvidence.persisted_total)}
                {evidenceMetric('Workflow-recorded resolutions', findingsEvidence.recorded_resolved)}
                {evidenceMetric('Independently verified resolutions', findingsEvidence.verified_resolved)}
                {evidenceMetric('Residual scan findings', verificationEvidence.residual_findings)}
                {evidenceMetric('Matched residual findings', findingsEvidence.verified_residual_count)}
                {evidenceMetric('Newly introduced findings', verificationEvidence.newly_introduced_findings)}
                {evidenceMetric('Comparable net finding reduction', verificationEvidence.comparable_net_finding_reduction_rate)}
                {evidenceMetric('Unique affected rows', rowEvidence.unique_affected)}
                {evidenceMetric('Verified removed rows', rowEvidence.removed_count)}
                {evidenceMetric('Verified quarantined rows', rowEvidence.quarantined_count)}
              </div>
              <p className="text-[11px] text-[var(--muted)]">Recorded workflow outcomes and independently verified detector matches are separate. Quarantined rows may overlap removed rows. Zero supported findings does not prove absence of leakage.</p>
              {Object.keys(verificationEvidence).length > 0 && (
                <details className="rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-3">
                  <summary className="cursor-pointer text-xs font-semibold">Aggregate detector verification and applicability</summary>
                  <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words text-[10px] text-[var(--muted)]">{JSON.stringify({
                    before_scan: verificationEvidence.before_scan,
                    after_scan: verificationEvidence.after_scan,
                    detector_changes: verificationEvidence.detector_changes,
                    detector_finding_matches: verificationEvidence.detector_finding_matches,
                    completed_at: verificationEvidence.completed_at,
                  }, null, 2)}</pre>
                </details>
              )}
            </section>
            <section className="space-y-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--ink)]">Dataset quality and partitions</h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {evidenceMetric('Original records', rowEvidence.original_count)}
                {evidenceMetric('Retained records', rowEvidence.retained_count)}
                {evidenceMetric('Retention rate', rowEvidence.retention_rate)}
                {evidenceMetric('Unique affected entities', rowEvidence.unique_affected_entities)}
                {evidenceMetric('Quality evidence status', qualityEvidence.status)}
                {evidenceMetric('Partition evidence status', partitionEvidence.status)}
              </div>
              <details className="rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-3">
                <summary className="cursor-pointer text-xs font-semibold">Recorded quality and partition evidence</summary>
                <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words text-[10px] text-[var(--muted)]">{JSON.stringify({ dataset_quality: qualityEvidence, partition_impact: partitionEvidence }, null, 2)}</pre>
              </details>
            </section>
            <section className="space-y-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--ink)]">Scientific model comparison</h2>
              {selectedEvaluationReferences.length > 0 && (
                <div className="grid gap-3 md:grid-cols-2">
                  {selectedEvaluationReferences.map((evaluation, index) => (
                    <article key={String(evaluation.evaluation_id ?? index)} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
                      <h3 className="break-all text-xs font-semibold text-[var(--ink)]">{String(evaluation.model_display_name ?? evaluation.model_artifact_id ?? 'Model identity unavailable')}</h3>
                      <p className="mt-1 break-all text-[10px] text-[var(--muted)]">Evaluation {present(evaluation.evaluation_id)} · {present(evaluation.evaluation_origin)}</p>
                      <p className="mt-1 text-[10px] text-[var(--muted)]">{present(evaluation.task_type)} · {present(evaluation.evaluated_samples)} evaluated records · {present(evaluation.created_at)}</p>
                      <p className="mt-1 break-all text-[10px] text-[var(--muted)]">Model SHA-256: {present(evaluation.model_sha256)}</p>
                      <details className="mt-2 rounded border border-[var(--line)] bg-[var(--surface-soft)] p-2">
                        <summary className="cursor-pointer text-[10px] font-medium">Recorded metrics and source scope</summary>
                        <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-words text-[10px] text-[var(--muted)]">{JSON.stringify({
                          metrics: evaluation.metrics,
                          per_class_metrics: evaluation.per_class_metrics,
                          confusion_matrix: evaluation.confusion_matrix,
                          source_scope: evaluation.source_scope,
                          split_protocol: evaluation.split_protocol,
                          training_configuration: evaluation.training_configuration,
                          prediction_level_evidence_status: evaluation.prediction_level_evidence_status,
                        }, null, 2)}</pre>
                      </details>
                    </article>
                  ))}
                </div>
              )}
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {evidenceMetric('Compatibility', compatibilityEvidence.status ?? reportComparison.status)}
                {evidenceMetric('Comparison purpose', comparisonEvidence.comparison_mode)}
                {evidenceMetric('Population relationship', matchedEvidence.population_relationship)}
                {evidenceMetric('Verified matched records', matchedEvidence.matched_record_count)}
                {evidenceMetric('Baseline-only records', matchedEvidence.baseline_only_record_count)}
                {evidenceMetric('Corrected-only records', matchedEvidence.corrected_only_record_count)}
                {evidenceMetric('Performance assessment', matchedEvidence.performance_assessment)}
              </div>
              {Array.isArray(compatibilityEvidence.warnings) && compatibilityEvidence.warnings.map((warning, index) => (
                <p key={index} className="text-xs text-[var(--muted)]">{String(warning)}</p>
              ))}
              {typeof compatibilityEvidence.status !== 'string' && typeof reportComparison.reason === 'string' && (
                <p className="text-xs text-[var(--muted)]">{reportComparison.reason}</p>
              )}
              {Object.keys(comparisonEvidence).length > 0 && (
                <details className="rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-3">
                  <summary className="cursor-pointer text-xs font-semibold">Persisted aggregate metrics and permitted differences</summary>
                  <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words text-[10px] text-[var(--muted)]">{JSON.stringify({
                    baseline_metrics: comparisonEvidence.baseline_metrics ?? comparisonEvidence.baselineMetrics,
                    corrected_metrics: comparisonEvidence.corrected_metrics ?? comparisonEvidence.correctedMetrics,
                    metric_deltas: comparisonEvidence.metric_deltas ?? comparisonEvidence.metricDeltas,
                    percentage_point_differences: comparisonEvidence.percentage_point_differences ?? comparisonEvidence.percentagePointDifferences,
                    metric_directions: comparisonEvidence.metric_directions ?? comparisonEvidence.metricDirections,
                    scientific_warnings: reportComparison.scientific_warnings,
                  }, null, 2)}</pre>
                </details>
              )}
            </section>
            <p className="text-[11px] text-[var(--muted)]">This report is a historical evidence snapshot, not a regulatory certification. Descriptive comparisons do not establish improvement; matched-subset metrics apply only to the verified intersection and do not establish causality, statistical significance, or generalization.</p>
          </div>
        )}
</>},
{title: "Summary", content: <>
        {/* Section 1: Executive Summary */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">01.</span>
            <span>Executive Summary</span>
          </h2>
          <p className="text-xs text-slate-700 leading-relaxed bg-slate-50 p-4 rounded-lg border border-slate-200">
            {report.executiveSummary}
          </p>
        </section>

        {/* Section 2: Dataset Integrity */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">02.</span>
            <span>Dataset Integrity</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.datasetIntegrity}
          </p>
        </section>

</>},
{title: "Findings", content: <>
        {/* Section 3: Leakage Findings */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">03.</span>
            <span>Persisted Impact Counts</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.leakageFindings}
          </p>
          {report.persistedContent?.impact.length ? (
            <div className="space-y-3 pt-2">
              {report.persistedContent.impact.map((metrics, index) => (
                <div key={report.persistedContent?.datasets[index]?.id ?? index} className="rounded-lg border border-slate-200 p-3">
                  <p className="mb-2 text-[11px] font-semibold text-slate-700">
                    {report.persistedContent?.datasets[index]?.name ?? `Persisted metric group ${index + 1}`}
                  </p>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                    {Object.entries(metrics).map(([key, value]) => (
                      <div key={key} className="p-2.5 bg-slate-50 rounded border border-slate-200 text-[11px]">
                        <span className="text-slate-500 block">{impactLabels[key] ?? key}</span>
                        <span className="font-bold text-slate-800">{value.toLocaleString()}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="pt-2 text-xs text-slate-600">Persisted impact counts are not available in this report.</p>
          )}
          <p className="text-[11px] text-slate-500">
            {hasSeverityBreakdown
              ? 'Aggregate severity counts are shown in the saved dataset evidence; record-level descriptions are withheld.'
              : 'A severity breakdown is unavailable in this historical snapshot. Missing evidence is not reconstructed.'}
          </p>
        </section>

</>},
{title: "Additional evidence", content: <>
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
            Persisted Dataset Manifest
          </h2>
          {report.persistedContent?.datasets.length ? (
            <TableRegion label="Persisted dataset manifest" className="rounded-lg border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    <th className="p-3 font-semibold">Dataset</th>
                    <th className="p-3 font-semibold">ID</th>
                    <th className="p-3 font-semibold">Format</th>
                    <th className="p-3 font-semibold">Persisted SHA-256</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {report.persistedContent.datasets.map((dataset) => (
                    <tr key={dataset.id || dataset.name}>
                      <td className="p-3">{dataset.name}</td>
                      <td className="p-3 font-mono">{dataset.id || 'Not available'}</td>
                      <td className="p-3">{dataset.format}</td>
                      <td className="p-3 font-mono break-all">{dataset.sha256 ?? 'Not available'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableRegion>
          ) : (
            <p className="text-xs text-slate-600">No persisted dataset manifest is available in this report.</p>
          )}
        </section>

        <section className="space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-900">
            Persisted profiling, analysis, remediation and verification
          </h2>
          {datasetReports.length ? datasetReports.map((datasetReport, index) => {
            const reportDataset = datasetReport.dataset as Record<string, unknown> | undefined;
            return (
              <div key={String(reportDataset?.id ?? index)} className="space-y-2 rounded-lg border border-slate-200 p-4">
                <h3 className="text-xs font-semibold text-slate-800">
                  {String(reportDataset?.name ?? 'Dataset')} · {String(reportDataset?.id ?? 'ID unavailable')}
                </h3>
                {persistedSections.map(([key, label]) => {
                  const value = datasetReport[key];
                  if (value === undefined) return null;
                  const valueRecord = value !== null && typeof value === 'object' && !Array.isArray(value)
                    ? value as Record<string, unknown>
                    : null;
                  return (
                    <details key={key} className="rounded border border-slate-100 bg-slate-50 px-3 py-2">
                      <summary className="cursor-pointer text-xs font-medium text-slate-700">
                        {label}
                        {valueRecord?.status ? ` · ${String(valueRecord.status).replaceAll('_', ' ')}` : ''}
                      </summary>
                      <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap break-words text-[10px] text-slate-600">
                        {JSON.stringify(value, null, 2)}
                      </pre>
                    </details>
                  );
                })}
              </div>
            );
          }) : (
            <p className="text-xs text-slate-600">This historical report predates the consolidated persisted report sections.</p>
          )}
        </section>


        {/* Section 4: Dataset Anomalies */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">04.</span>
            <span>Dataset Anomalies</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.datasetAnomalies}
          </p>
        </section>

        {/* Section 5: Model Integrity */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">05.</span>
            <span>Model Integrity</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.modelIntegrity}
          </p>
        </section>

        {/* Section 6: Inference Provenance */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">06.</span>
            <span>Inference Provenance</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.inferenceProvenance}
          </p>
        </section>

        {/* Section 7: Distribution Shift */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">07.</span>
            <span>Distribution Shift</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.distributionShift}
          </p>
        </section>

        {/* Section 8: Performance Impact */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">08.</span>
            <span>Performance Impact</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.performanceImpact}
          </p>
        </section>

        {/* Section 9: Evidence */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">09.</span>
            <span>Evidence</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.evidence}
          </p>
        </section>

        {/* Section 10: Risk Assessment */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">10.</span>
            <span>Risk Assessment</span>
          </h2>
          <p className="text-xs text-slate-600 leading-relaxed">
            {report.sections.riskAssessment}
          </p>
        </section>

        {/* Section 11: Limitations */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">11.</span>
            <span>Limitations</span>
          </h2>
          <ul className="list-disc list-inside space-y-1 text-xs text-slate-600 bg-slate-50 p-4 rounded-lg border border-slate-200">
            {report.sections.limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </section>

        {/* Section 12: Recommended Disposition */}
        <section className="space-y-2">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
            <span className="text-blue-700">12.</span>
            <span>Recommended Disposition</span>
          </h2>
          <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/70 text-xs text-amber-900 space-y-2">
            <p className="font-semibold text-amber-900">
              {report.sections.recommendedDisposition}
            </p>
            <div className="pt-2 border-t border-amber-200 text-[11px] text-amber-800 flex items-start gap-1.5">
              <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
              <span>
                IMPORTANT: These dispositions are project-defined assurance recommendations formulated for ML pipelines, not official government or regulatory classifications.
              </span>
            </div>
          </div>
        </section>

</>}]}/>
        {/* Document Footer */}
        <div className="pt-6 border-t border-slate-200 flex flex-col sm:flex-row items-center justify-between text-[11px] font-mono text-slate-500">
          <span>Generated by DataLeakGuard-CV from persisted application records</span>
          <span>Persisted Report ID · {report.id}</span>
        </div>
      </div>
    </div>
  );
};
