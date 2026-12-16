import { Link, useLocation } from 'react-router-dom';

export function DatasetWorkflowNav({ datasetId, current }: { datasetId: string; current?: 'setup' | 'scan' | 'findings' | 'repair' }) {
  const location = useLocation();
  const base = `/datasets/${datasetId}`;
  const tab = location.pathname === base ? new URLSearchParams(location.search).get('tab') ?? 'overview' : null;
  const links = [
    { label: 'Overview', to: base, active: tab === 'overview' },
    { label: 'Profile', to: `${base}?tab=profile`, active: tab === 'profile' },
    { label: 'Findings', to: `/leakage-analysis/${datasetId}`, active: current === 'findings' || tab === 'integrity' },
    { label: 'Partitions', to: `${base}?tab=distribution`, active: tab === 'distribution' },
    { label: 'Repair', to: `/repair/${datasetId}`, active: current === 'repair' },
    { label: 'History', to: `${base}?tab=history`, active: tab === 'history' },
    ...(current === 'setup' ? [{ label: 'Scan setup', to: `/analysis-setup/${datasetId}`, active: true }]
      : current === 'scan' ? [{ label: 'Scan', to: `/analysis/${datasetId}`, active: true }] : []),
  ];
  return <nav aria-label="Dataset workflow" className="data-workspace-nav">
    {links.map(link => <Link
      key={link.label}
      to={link.to}
      aria-current={link.active ? 'page' : undefined}
      className="workspace-tab"
    >{link.label}</Link>)}
  </nav>;
}
