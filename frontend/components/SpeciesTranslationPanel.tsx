'use client';

import type { TranslationResponse } from '@/lib/types';

interface SpeciesTranslationPanelProps {
  translation: TranslationResponse;
}

export default function SpeciesTranslationPanel({ translation }: SpeciesTranslationPanelProps) {
  const delta = translation.translation.indian_vs_western_delta_pct;

  return (
    <div className="glass-card p-6 space-y-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Species Translation</p>
          <h3 className="mt-2 text-xl font-semibold text-white">Rat to Indian Human Prediction</h3>
        </div>
        <div className="rounded-2xl border border-cyan-800/40 bg-cyan-950/20 px-4 py-3 text-right">
          <p className="text-xs uppercase tracking-[0.2em] text-cyan-300">Confidence</p>
          <p className="mt-1 text-lg font-semibold text-cyan-100">{Math.round(translation.translation.confidence_score * 100)}%</p>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Predicted Cmax" value={translation.translation.predicted_Cmax.toFixed(2)} />
        <Metric label="Predicted AUC" value={translation.translation.predicted_AUC.toFixed(2)} />
        <Metric label="Predicted T1/2" value={translation.translation.predicted_T_half.toFixed(2)} />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Indian Delta vs Western</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <DeltaBadge label="Cmax" value={delta.Cmax_pct} />
            <DeltaBadge label="AUC" value={delta.AUC_pct} />
          </div>
          <p className="mt-4 text-sm text-slate-400">{translation.confidence_note}</p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Scaling Method</p>
          <p className="mt-3 text-sm font-semibold text-white">{translation.translation.scaling_method}</p>
          <dl className="mt-4 space-y-2 text-sm text-slate-300">
            <Row label="CYP factor" value={translation.translation.cyp_correction_factor.toFixed(3)} />
            <Row label="Renal factor" value={translation.translation.renal_correction_factor.toFixed(3)} />
            <Row label="NAT2 factor" value={translation.translation.nat2_correction_factor.toFixed(3)} />
          </dl>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
        <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Warnings</p>
        <ul className="mt-3 space-y-2 text-sm text-slate-300">
          {translation.translation.warnings.map((warning) => (
            <li key={warning} className="rounded-xl border border-slate-800 bg-slate-900/70 px-3 py-2">
              {warning}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
      <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{label}</p>
      <p className="mt-2 text-lg font-semibold text-white">{value}</p>
    </div>
  );
}

function DeltaBadge({ label, value }: { label: string; value: number }) {
  const tone = value > 25 ? 'border-red-500/50 bg-red-950/30 text-red-200' : 'border-amber-500/40 bg-amber-950/20 text-amber-200';
  return <span className={`rounded-full border px-3 py-2 text-xs font-semibold uppercase tracking-[0.2em] ${tone}`}>{label} {value.toFixed(1)}%</span>;
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <dt className="text-slate-500">{label}</dt>
      <dd className="font-medium text-white">{value}</dd>
    </div>
  );
}

