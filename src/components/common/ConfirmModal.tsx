import React, { useEffect, useId, useRef } from 'react';
import { AlertCircle } from 'lucide-react';

interface ConfirmModalProps {
  isOpen: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  isDestructive?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmModal: React.FC<ConfirmModalProps> = ({
  isOpen,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  isDestructive = false,
  onConfirm,
  onCancel
}) => {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const descriptionId = useId();
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!isOpen || !dialog) return;
    dialog.showModal();
    return () => { if (dialog.open) dialog.close(); };
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <dialog
      ref={dialogRef}
      className="workspace-confirm"
      aria-labelledby={titleId}
      aria-describedby={descriptionId}
      onCancel={(event) => { event.preventDefault(); onCancel(); }}
    >
        <div className="flex items-start gap-3">
          <AlertCircle aria-hidden="true" size={20} className={`mt-0.5 shrink-0 ${isDestructive ? 'text-[var(--danger)]' : 'text-[var(--info)]'}`} />
          <div className="flex-1 min-w-0">
            <h2 id={titleId} className="font-semibold">{title}</h2>
            <p id={descriptionId} className="mt-2 text-sm text-[var(--muted)]">{message}</p>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap justify-end gap-2 border-t border-[var(--line)] pt-4">
          <button type="button" autoFocus onClick={onCancel} className="button-secondary">
            {cancelLabel}
          </button>
          <button type="button" onClick={onConfirm} className={isDestructive ? 'button-danger' : 'button-primary'}>
            {confirmLabel}
          </button>
        </div>
    </dialog>
  );
};
