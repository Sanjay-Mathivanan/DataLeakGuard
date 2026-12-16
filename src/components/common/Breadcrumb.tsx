import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

export const Breadcrumb: React.FC = () => {
  const location = useLocation();
  const pathnames = location.pathname.split('/').filter((x) => x);

  const getBreadcrumbLabel = (part: string) => {
    switch (part) {
      case 'dashboard':
        return 'Overview';
      case 'datasets':
        return 'Datasets';
      case 'leakage-analysis':
        return 'Findings';
      case 'repair':
        return 'Repair';
      case 'model-integrity':
        return 'Models';
      case 'inference-provenance':
        return 'Predictions';
      case 'distribution-shift':
        return 'Distribution shift';
      case 'impact-analysis':
        return 'Impact analysis';
      case 'reports':
        return 'Reports';
      case 'analysis':
        return 'Leakage scan';
      case 'analysis-setup':
        return 'Scan setup';
      case 'remediation':
        return 'Repair';
      case 'distribution-analysis':
        return 'Partition comparison';
      case 'model-evaluation':
        return 'Model evaluation';
      case 'account':
        return 'Settings';
      default:
        return /^[0-9a-f]{8}-[0-9a-f-]{27,}$/i.test(part) ? 'Details' : part.replaceAll('-', ' ');
    }
  };

  return (
    <nav aria-label="Breadcrumb" className="workspace-breadcrumb flex min-w-0 items-center gap-2 text-sm font-medium">
      <Link to="/dashboard" aria-current={pathnames[0] === 'dashboard' ? 'page' : undefined} className="flex shrink-0 items-center gap-1.5 transition-colors">
        <Home className="w-3.5 h-3.5" aria-hidden="true" />
        <span>Overview</span>
      </Link>

      {pathnames[0] !== 'dashboard' && pathnames.map((value, index) => {
        const to = `/${pathnames.slice(0, index + 1).join('/')}`;
        const routeRoot = `/${pathnames[0]}`;
        const linkTo = ['/', '/dashboard', '/datasets', '/model-integrity', '/inference-provenance', '/model-evaluation', '/distribution-shift', '/distribution-analysis', '/impact-analysis', '/reports', '/account'].includes(to)
          ? to
          : routeRoot === '/analysis' || routeRoot === '/analysis-setup' || routeRoot === '/leakage-analysis' || routeRoot === '/repair' || routeRoot === '/remediation'
            ? '/datasets'
            : routeRoot;
        const isLast = index === pathnames.length - 1;
        const label = getBreadcrumbLabel(value);

        return (
          <React.Fragment key={to}>
            <ChevronRight className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
            {isLast ? (
              <span aria-current="page" className="font-semibold truncate" title={label}>{label}</span>
            ) : (
              <Link to={linkTo} className="hover:text-slate-900 transition-colors truncate max-w-[150px]">
                {label}
              </Link>
            )}
          </React.Fragment>
        );
      })}
    </nav>
  );
};
