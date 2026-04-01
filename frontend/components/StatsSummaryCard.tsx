'use client';

import type { PopulationPKResult } from '@/lib/types';

interface StatsSummaryCardProps {
  result: PopulationPKResult;
}

export default function StatsSummaryCard({ result }: StatsSummaryCardProps) {
  return (
    <div className="glass-card p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Population Summary</p>
          <h2 className="mt-2 text-2xl font-semibold text-white">{result.n_patients} Virtual Indian Patients</h2>
        </div>
        <div className="grid min-w-[280px] grid-cols-2 gap-3">
          <Metric title="Cmax Median" value={`${result.Cmax_median.toFixed(2)} ug/mL`} subtitle={`IQR ${result.Cmax_p25.toFixed(2)}-${result.Cmax_p75.toFixed(2)}`} />
          <Metric title="AUC Median" value={result.AUC_median.toFixed(2)} subtitle={`P5 ${result.AUC_p5.toFixed(2)} / P95 ${result.AUC_p95.toFixed(2)}`} />
          <Metric title="T1/2 Median" value={`${result.T_half_median.toFixed(2)} hr`} subtitle={`P5 ${result.T_half_p5.toFixed(2)} / P95 ${result.T_half_p95.toFixed(2)}`} />
          <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Threshold Risk</p>
            <p className={`mt-2 text-lg font-semibold ${result.pct_exceeding_tox_threshold > 5 ? 'text-rose-300' : 'text-white'}`}>
              {result.pct_exceeding_tox_threshold.toFixed(1)}% above tox
            </p>
            <p className={`mt-1 text-sm ${result.pct_below_efficacy_threshold > 10 ? 'text-amber-300' : 'text-slate-400'}`}>
              {result.pct_below_efficacy_threshold.toFixed(1)}% below efficacy
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function Metric({ title, value, subtitle }: { title: string; value: string; subtitle: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
      <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{title}</p>
      <p className="mt-2 text-lg font-semibold text-white">{value}</p>
      <p className="mt-1 text-xs text-slate-400">{subtitle}</p>
    </div>
  );
}

