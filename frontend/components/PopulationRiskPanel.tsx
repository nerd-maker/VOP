'use client';

import type { PopulationPKResult } from '@/lib/types';

const severityStyles: Record<string, string> = {
  CRITICAL: 'border-red-500 bg-red-50 text-red-800',
  HIGH: 'border-amber-500 bg-amber-50 text-amber-800',
  LOW: 'border-green-400 bg-green-50 text-green-800',
};

interface PopulationRiskPanelProps {
  result: PopulationPKResult;
}

export default function PopulationRiskPanel({ result }: PopulationRiskPanelProps) {
  return (
    <div className="glass-card p-6 space-y-4">
      <div>
        <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Population Risk</p>
        <h3 className="mt-2 text-xl font-semibold text-white">Indian Risk Flags</h3>
      </div>

      <div className="rounded-2xl border border-emerald-700/40 bg-emerald-950/20 p-4">
        <p className="text-xs uppercase tracking-[0.2em] text-emerald-300">Dose Recommendation</p>
        <p className="mt-2 text-sm font-medium text-emerald-100">{result.dose_recommendation}</p>
      </div>

      <div className="space-y-3">
        {result.indian_risk_flags.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4 text-sm text-slate-400">
            No population-level Indian risk flags were triggered for this batch.
          </div>
        ) : (
          result.indian_risk_flags.map((flag) => (
            <div key={flag.flag} className={`rounded-2xl border p-4 ${severityStyles[flag.severity] || severityStyles.LOW}`}>
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-semibold">{flag.flag}</p>
                <span className="text-[10px] uppercase tracking-[0.25em]">{flag.severity}</span>
              </div>
              <p className="mt-2 text-sm">{flag.detail}</p>
              <p className="mt-2 text-sm font-medium">{flag.recommendation}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

