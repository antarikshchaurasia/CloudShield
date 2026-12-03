import React from 'react';
import { X, ArrowRight, CheckCircle2, FileDiff, ShieldCheck } from 'lucide-react';

export const DiffViewerModal = ({
  isOpen,
  onClose,
  jobId = 'REM-109',
  title = 'YAML & Runtime Configuration Delta',
  beforeText = '',
  afterText = '',
}) => {
  if (!isOpen) return null;

  const beforeLines = (beforeText || 'storage:\n  public_access: true\n  encryption_required: false').split('\n');
  const afterLines = (afterText || 'storage:\n  public_access: false\n  encryption_required: true\n  algorithm: AES-256').split('\n');

  return (
    <div
      className="fixed inset-0 z-[90] flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4 animate-fadeIn"
      role="dialog"
      aria-modal="true"
    >
      <div className="cyber-card w-full max-w-3xl p-5 rounded-2xl border-cyan-500/40 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <FileDiff size={18} className="text-cyan-400" />
            <div>
              <h3 className="font-heading text-base font-bold text-white">
                Before / After Remediation Diff • {jobId}
              </h3>
              <p className="text-[11px] font-mono text-slate-400">{title}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/60"
            aria-label="Close diff modal"
          >
            <X size={16} />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 font-mono text-xs">
          <div className="rounded-xl bg-rose-950/20 border border-rose-500/30 p-3 space-y-1.5">
            <span className="text-[10px] font-bold uppercase text-rose-400 block">
              BEFORE STATE (PRE-REMEDIATION)
            </span>
            <pre className="text-[11px] text-rose-200 overflow-x-auto leading-relaxed">
              {beforeLines.map((line, idx) => `- ${line}`).join('\n')}
            </pre>
          </div>

          <div className="rounded-xl bg-emerald-950/20 border border-emerald-500/30 p-3 space-y-1.5">
            <span className="text-[10px] font-bold uppercase text-emerald-400 block">
              AFTER STATE (POST-PATCH TARGET)
            </span>
            <pre className="text-[11px] text-emerald-200 overflow-x-auto leading-relaxed">
              {afterLines.map((line, idx) => `+ ${line}`).join('\n')}
            </pre>
          </div>
        </div>

        <div className="flex items-center justify-between pt-2 border-t border-slate-800 text-xs font-mono">
          <span className="flex items-center gap-1.5 text-emerald-400">
            <ShieldCheck size={14} />
            Allowlisted Deterministic Patch Verified
          </span>
          <button type="button" onClick={onClose} className="btn-cyan text-xs py-1.5 px-4">
            <CheckCircle2 size={14} />
            <span>Close Preview</span>
          </button>
        </div>
      </div>
    </div>
  );
};
