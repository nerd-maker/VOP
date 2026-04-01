'use client';

import type { BridgingReportResponse } from '@/lib/types';

interface BridgingReportProps {
  report: BridgingReportResponse;
}

export default function BridgingReport({ report }: BridgingReportProps) {
  return (
    <div className="glass-card p-6 space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Western to Indian Bridging</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">CDSCO-Ready Bridging Report</h2>
        </div>
        <span className="rounded-full border border-cyan-800/40 bg-cyan-950/20 px-4 py-2 text-xs uppercase tracking-[0.2em] text-cyan-200">
          {report.clinical_significance}
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <Metric title="Indian Cmax" value={report.indian_Cmax_ug_mL.toFixed(2)} />
        <Metric title="Indian AUC" value={report.indian_AUC_ug_hr_mL.toFixed(2)} />
        <Metric title="Cmax Delta" value={`${report.Cmax_delta_pct.toFixed(1)}%`} />
        <Metric title="AUC Delta" value={`${report.AUC_delta_pct.toFixed(1)}%`} />
      </div>

      <div className="rounded-2xl border border-amber-800/40 bg-amber-950/20 p-4">
        <p className="text-xs uppercase tracking-[0.2em] text-amber-300">Dose Recommendation</p>
        <p className="mt-2 text-sm font-medium text-amber-100">{report.dose_recommendation}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Risk Flags</p>
          <div className="mt-3 space-y-3">
            {report.risk_flags.map((flag) => (
              <div key={`${flag.flag}-${flag.detail}`} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm font-semibold text-white">{flag.flag}</p>
                  <span className="text-[10px] uppercase tracking-[0.2em] text-slate-400">{flag.severity}</span>
                </div>
                <p className="mt-2 text-sm text-slate-300">{flag.detail}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Subgroup Analysis</p>
          <div className="mt-3 space-y-3">
            {Object.entries(report.subgroup_analysis).map(([key, subgroup]) => (
              <div key={key} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm font-semibold capitalize text-white">{key.replaceAll('_', ' ')}</p>
                  <span className="text-xs text-slate-400">AUC x{subgroup.AUC_multiplier}</span>
                </div>
                <p className="mt-2 text-sm text-slate-300">{subgroup.recommendation}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-cyan-800/30 bg-slate-950/40 p-4">
        <p className="text-xs uppercase tracking-[0.2em] text-cyan-300">CDSCO Bridging Statement</p>
        <textarea
          readOnly
          value={report.cdsco_bridging_statement}
          className="mt-3 min-h-[180px] w-full rounded-2xl border border-slate-800 bg-slate-950/70 p-4 text-sm text-slate-200 outline-none"
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">ICH E5 Assessment</p>
          <p className="mt-3 text-sm text-slate-300">{report.ich_e5_assessment}</p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Validation Note</p>
          <p className="mt-3 text-sm text-slate-300">
            Confidence score {Math.round(report.confidence_score * 100)}%.{' '}
            {report.requires_local_pk_study ? 'Local PK study still recommended.' : 'No local PK study flagged by this computational bridge.'}
          </p>
        </div>
      </div>
    </div>
  );
}

function Metric({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
      <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{title}</p>
      <p className="mt-2 text-lg font-semibold text-white">{value}</p>
    </div>
  );
}

