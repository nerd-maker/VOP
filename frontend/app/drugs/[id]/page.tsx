'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { drugApi } from '@/lib/api';
import type { Drug } from '@/lib/types';

export default function DrugDetailPage() {
  const params = useParams();
  const [drug, setDrug] = useState<Drug | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (params.id) {
      drugApi.get(params.id as string).then((res) => {
        setDrug(res.data);
        setLoading(false);
      }).catch(() => setLoading(false));
    }
  }, [params.id]);

  if (loading) return <div className="max-w-4xl mx-auto px-4 py-12"><div className="glass-card p-8 animate-pulse"><div className="h-8 bg-slate-800 rounded w-48" /></div></div>;
  if (!drug) return <div className="max-w-4xl mx-auto px-4 py-12 text-center text-slate-400">Drug not found</div>;

  const cypFlags = [
    { label: 'CYP3A4', active: drug.cyp3a4_substrate },
    { label: 'CYP2C19', active: drug.cyp2c19_substrate, important: true },
    { label: 'CYP2D6', active: drug.cyp2d6_substrate },
    { label: 'CYP3A5', active: drug.cyp3a5_substrate, important: true },
    { label: 'NAT2', active: drug.nat2_substrate, critical: true },
    { label: 'P-gp', active: drug.pgp_substrate },
  ];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold text-white mb-2">💊 {drug.name}</h1>
      {drug.drug_class && <span className="status-badge bg-blue-900/40 text-blue-400 border border-blue-800/50">{drug.drug_class}</span>}

      <div className="grid md:grid-cols-2 gap-6 mt-8">
        {/* Properties */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-slate-300 mb-4">Physical Properties</h3>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between"><span className="text-slate-500">MW</span><span className="text-white font-mono">{drug.molecular_weight} g/mol</span></div>
            <div className="flex justify-between"><span className="text-slate-500">LogP</span><span className="text-white font-mono">{drug.logP}</span></div>
            {drug.pKa && <div className="flex justify-between"><span className="text-slate-500">pKa</span><span className="text-white font-mono">{drug.pKa}</span></div>}
            <div className="flex justify-between"><span className="text-slate-500">Protein Binding</span><span className="text-white font-mono">{drug.protein_binding}%</span></div>
          </div>
          {drug.smiles && (
            <div className="mt-4 p-3 bg-slate-900 rounded-lg">
              <div className="text-xs text-slate-500 mb-1">SMILES</div>
              <div className="text-xs font-mono text-slate-300 break-all">{drug.smiles}</div>
            </div>
          )}
        </div>

        {/* CYP Flags */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-slate-300 mb-4">CYP Substrate Flags</h3>
          <div className="space-y-2">
            {cypFlags.map((f) => (
              <div key={f.label}
                className={`flex items-center gap-3 p-3 rounded-lg ${
                  f.active
                    ? f.critical ? 'bg-rose-900/20 border border-rose-800/40'
                    : f.important ? 'bg-amber-900/20 border border-amber-800/40'
                    : 'bg-emerald-900/20 border border-emerald-800/40'
                    : 'bg-slate-900/30'
                }`}>
                <span className={`w-2 h-2 rounded-full ${f.active ? 'bg-emerald-400' : 'bg-slate-700'}`} />
                <span className={f.active ? 'text-white font-medium' : 'text-slate-600'}>{f.label}</span>
                {f.active && f.critical && <span className="ml-auto text-xs text-rose-400">CRITICAL</span>}
                {f.active && f.important && !f.critical && <span className="ml-auto text-xs text-amber-400">HIGH PRIORITY</span>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
