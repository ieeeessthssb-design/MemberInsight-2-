import { useEffect, useRef, useState } from 'react';
import PropTypes from 'prop-types';
import { AlertTriangle, X } from 'lucide-react';

/**
 * Reusable confirm/alert dialog replacing native window.confirm/window.alert.
 *
 * App.jsx owns the dialog list state and renders <ConfirmDialogHost /> once at
 * the root. Each dialog carries an `_resolve` callback that receives `true`
 * (confirm button) or `false` (dismissed / cancel / overlay click).
 */

const DANGER_ACTIONS = new Set(['delete', 'reject']);

export function ConfirmDialogHost({ dialogs, onResolve }) {
  if (dialogs.length === 0) return null;
  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
      {dialogs.map((d) => (
        <DialogCard key={d.id} dialog={d} onResolve={onResolve} />
      ))}
    </div>
  );
}

ConfirmDialogHost.propTypes = {
  dialogs: PropTypes.arrayOf(PropTypes.object).isRequired,
  onResolve: PropTypes.func.isRequired,
};

function DialogCard({ dialog, onResolve }) {
  const danger = DANGER_ACTIONS.has(dialog.action);
  const cancelRef = useRef(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    cancelRef.current?.focus();
  }, []);

  function settle(value) {
    if (busy) return;
    setBusy(true);
    onResolve(dialog.id, value);
  }

  return (
    <div
      className="absolute inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={() => settle(false)}
      data-testid={`dialog-${dialog.action}`}
    >
      <div
        className="relative bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md p-6"
        role="alertdialog"
        aria-modal="true"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={() => settle(false)}
          className="absolute top-4 right-4 p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          aria-label="Close dialog"
        >
          <X size={16} />
        </button>

        <div className={`p-2.5 w-fit rounded-xl mb-4 ${danger ? 'bg-red-50 text-red-600' : 'bg-indigo-50 text-indigo-600'}`}>
          <AlertTriangle size={20} />
        </div>

        <h3 className="text-lg font-bold text-slate-800 mb-1.5">{dialog.title}</h3>
        {dialog.message && <p className="text-sm text-slate-500 leading-relaxed mb-5">{dialog.message}</p>}

        <div className="flex gap-2 justify-end">
          <button
            ref={cancelRef}
            onClick={() => settle(false)}
            className="px-4 py-2 text-sm font-semibold text-slate-600 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors"
          >
            {dialog.cancelLabel || 'Cancel'}
          </button>
          <button
            onClick={() => settle(true)}
            className={`px-4 py-2 text-sm font-semibold text-white rounded-xl transition-colors ${
              danger ? 'bg-red-600 hover:bg-red-700' : 'bg-indigo-600 hover:bg-indigo-700'
            }`}
          >
            {dialog.confirmLabel || 'Confirm'}
          </button>
        </div>
      </div>
    </div>
  );
}

DialogCard.propTypes = {
  dialog: PropTypes.shape({
    id: PropTypes.oneOfType([PropTypes.number, PropTypes.string]).isRequired,
    action: PropTypes.string,
    title: PropTypes.string.isRequired,
    message: PropTypes.string,
    cancelLabel: PropTypes.string,
    confirmLabel: PropTypes.string,
  }).isRequired,
  onResolve: PropTypes.func.isRequired,
};
