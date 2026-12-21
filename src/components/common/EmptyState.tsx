import React from 'react';
import { LucideIcon, FileQuestion } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  icon?: LucideIcon;
  actionLabel?: string;
  onAction?: () => void;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  icon: Icon = FileQuestion,
  actionLabel,
  onAction
}) => {
  return (
    <div className="workspace-empty flex flex-col items-center justify-center gap-2 border border-dashed border-[var(--line)] text-center">
      <div className="rounded-lg p-2 text-[var(--muted)]">
        <Icon className="h-5 w-5" aria-hidden="true" />
      </div>
      <p className="text-sm font-semibold text-[var(--ink)]">{title}</p>
      <p className="max-w-sm text-sm leading-relaxed">{description}</p>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="button-primary mt-2"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};
