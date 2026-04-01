'use client';

import type { ADMETPredictionResponse } from '@/lib/types';

const SEVERITY_STYLES = {
  CRITICAL: { bg: 'bg-red-50', border: 'border-red-500', text: 'text-red-800', badge: 'bg-red-600' },
  HIGH: { bg: 'bg-amber-50', border: 'border-amber-500', text: 'text-amber-800', badge: 'bg-amber-600' },
  LOW: { bg: 'bg-green-50', border: 'border-green-400', text: 'text-green-800', badge: 'bg-green-600' },
} as const;

interface ADMETPanelProps {
  admet: ADMETPredictionResponse;
}

export default function ADMETPanel({ admet }: ADMETPanelProps) {
  return (
    <div className="glass-card p-6 space-y-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Phase 3 ADMET</p>
          <h3 className="mt-2 text-xl font-semibold text-white">India Risk Flags</h3>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-right">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">QED Score</p>
          <p className="mt-1 text-lg font-semibold text-white">{admet.qed_score.toFixed(3)}</p>
        </div>
      </div>

      <div>
        {admet.india_notes.length === 0 ? (
          <div className="rounded-2xl border border-emerald-900/30 bg-emerald-950/15 p-4 text-sm text-emerald-200">
            No India-specific risk flags detected for this structure.
          </div>
        ) : (
          admet.india_notes.map((note, index) => {
            const severity = index === 0 && admet.india_nat2_risk
              ? 'CRITICAL'
              : admet.india_cyp2c19_risk || admet.india_ckd_risk
                ? 'HIGH'
                : 'LOW';
            const style = SEVERITY_STYLES[severity as keyof typeof SEVERITY_STYLES];
            return (
              <div key={`${severity}-${index}`} className={`${style.bg} border-l-4 ${style.border} mb-3 rounded-r p-4`}>
                <div className="mb-2 flex items-center gap-2">
                  <span className={`${style.badge} rounded px-2 py-1 text-xs font-bold text-white`}>{severity}</span>
                  <span className={`${style.text} text-sm font-semibold`}>INDIA POPULATION RISK</span>
                </div>
                <p className={`${style.text} text-sm`}>{note}</p>
              </div>
            );
          })
        )}
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <MetricCard label="Oral BA" value={`${Math.round(admet.predicted_oral_bioavailability * 100)}%`} />
        <MetricCard label="BCS Class" value={admet.bcs_class} />
        <MetricCard label="Protein Binding" value={`${Math.round(admet.predicted_protein_binding * 100)}%`} />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Molecular Properties</p>
          <dl className="mt-3 space-y-2 text-sm text-slate-300">
            <PropertyRow label="Molecular Weight" value={admet.molecular_weight.toFixed(2)} />
            <PropertyRow label="LogP" value={admet.logP.toFixed(2)} />
            <PropertyRow label="TPSA" value={admet.tpsa.toFixed(2)} />
            <PropertyRow label="HBD / HBA" value={`${admet.hbd} / ${admet.hba}`} />
            <PropertyRow label="Rotatable Bonds" value={String(admet.rotatable_bonds)} />
          </dl>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Risk Classification</p>
          <dl className="mt-3 space-y-2 text-sm text-slate-300">
            <PropertyRow label="Hepatotoxicity" value={admet.hepatotoxic_risk} />
            <PropertyRow label="Nephrotoxicity" value={admet.nephrotoxic_risk} />
            <PropertyRow label="Cardiotoxicity" value={admet.cardiotoxic_risk} />
            <PropertyRow label="Mutagenicity" value={admet.mutagenic_risk} />
            <PropertyRow label="Permeability" value={admet.predicted_permeability} />
          </dl>
        </div>
      </div>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
      <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{label}</p>
      <p className="mt-2 text-lg font-semibold text-white">{value}</p>
    </div>
  );
}

function PropertyRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <dt className="text-slate-500">{label}</dt>
      <dd className="font-medium text-white">{value}</dd>
    </div>
  );
}

