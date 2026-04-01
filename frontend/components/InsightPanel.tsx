'use client';

import type { InsightResponse, InsightSummary } from '@/lib/types';

interface InsightPanelProps {
  summary?: InsightSummary;
  insights: InsightResponse[];
}

const severityStyles: Record<string, string> = {
  info: 'border-sky-800/50 bg-sky-950/20 text-sky-300',
  warning: 'border-amber-800/50 bg-amber-950/20 text-amber-300',
  critical: 'border-rose-800/50 bg-rose-950/20 text-rose-300',
};

export default function InsightPanel({ summary, insights }: InsightPanelProps) {
  return (
    <div className="glass-card p-6 space-y-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Decision Support</p>
          <h3 className="mt-2 text-xl font-semibold text-white">Insight Panel</h3>
        </div>
        {summary && (
          <div className="rounded-2xl border border-emerald-800/40 bg-emerald-950/20 px-4 py-3 text-right">
            <p className="text-xs uppercase tracking-[0.2em] text-emerald-400">Risk Flag</p>
            <p className="mt-1 text-sm font-semibold text-emerald-200">
              {summary.risk_flags[0]?.flag || summary.indian_vs_western_delta?.flag || 'NO_MAJOR_SIGNAL'}
            </p>
          </div>
        )}
      </div>

      {summary && (
        <div className="grid gap-3 md:grid-cols-3">
          <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Indian Cmax</p>
            <p className="mt-2 text-lg font-semibold text-white">{summary.Cmax?.toFixed(2) ?? 'n/a'}</p>
          </div>
          <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Indian AUC</p>
            <p className="mt-2 text-lg font-semibold text-white">{summary.AUC?.toFixed(2) ?? 'n/a'}</p>
          </div>
          <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Recommended Action</p>
            <p className="mt-2 text-sm font-semibold text-white">{summary.dose_recommendation ?? 'n/a'}</p>
          </div>
        </div>
      )}

      {summary?.indian_vs_western_delta && (
        <div className="rounded-2xl border border-cyan-800/40 bg-cyan-950/15 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-cyan-300">Indian vs Western Delta</p>
          <p className="mt-2 text-sm text-slate-200">
            Cmax {summary.indian_vs_western_delta.Cmax_percent_higher?.toFixed(1) ?? 'n/a'}% higher, AUC{' '}
            {summary.indian_vs_western_delta.AUC_percent_higher?.toFixed(1) ?? 'n/a'}% higher.
          </p>
          <p className="mt-2 text-sm text-slate-400">{summary.indian_vs_western_delta.clinical_significance}</p>
        </div>
      )}

      <div className="space-y-3">
        {summary?.risk_flags.map((flag) => (
          <div
            key={flag.flag}
            className={`rounded-2xl border p-4 ${severityStyles[flag.severity.toLowerCase()] ?? severityStyles.info}`}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold">{flag.flag.replaceAll('_', ' ')}</p>
              <span className="text-[10px] uppercase tracking-[0.25em]">{flag.severity}</span>
            </div>
            <p className="mt-2 text-sm opacity-90">{flag.detail}</p>
            <p className="mt-2 text-sm font-medium opacity-90">{flag.recommendation}</p>
          </div>
        ))}
        {insights.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-950/30 p-4 text-sm text-slate-400">
            No comparison insights yet. Select at least two completed runs to generate workflow-level analysis.
          </div>
        ) : (
          insights.map((insight) => (
            <div
              key={`${insight.type}-${insight.message}`}
              className={`rounded-2xl border p-4 ${severityStyles[insight.severity] ?? severityStyles.info}`}
            >
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-semibold">{insight.message}</p>
                <span className="text-[10px] uppercase tracking-[0.25em]">{insight.severity}</span>
              </div>
              {insight.detail && <p className="mt-2 text-sm opacity-90">{insight.detail}</p>}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
