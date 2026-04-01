'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { drugApi } from '@/lib/api';
import type { DrugListItem } from '@/lib/types';

export default function DrugsPage() {
  const [drugs, setDrugs] = useState<DrugListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [classFilter, setClassFilter] = useState('');

  useEffect(() => {
    const params: Record<string, string> = {};
    if (classFilter) params.drug_class = classFilter;
    drugApi.list(params).then((res) => {
      setDrugs(res.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [classFilter]);

  const classes = ['TB Drug', 'Antidiabetic', 'Cardiovascular', 'Antibiotic', 'CNS', 'Other'];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">💊 Drug Library</h1>
          <p className="text-slate-400 mt-1">Manage drugs with India-specific CYP substrate flags</p>
        </div>
        <Link href="/simulate" className="btn-primary">+ New Simulation</Link>
      </div>

      {/* Filters */}
      <div className="flex gap-2 mb-6 flex-wrap">
        <button onClick={() => setClassFilter('')}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-all
            ${!classFilter ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-400 hover:bg-slate-700'}`}>
          All
        </button>
        {classes.map((c) => (
          <button key={c} onClick={() => setClassFilter(c)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all
              ${classFilter === c ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-400 hover:bg-slate-700'}`}>
            {c}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="glass-card p-6 animate-pulse"><div className="h-6 bg-slate-800 rounded w-48" /></div>
          ))}
        </div>
      ) : drugs.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <div className="text-6xl mb-4">🧪</div>
          <h3 className="text-xl font-bold text-slate-300 mb-2">No drugs yet</h3>
          <p className="text-slate-500 mb-6">Start by adding a drug to your library</p>
          <Link href="/simulate" className="btn-primary">Add Drug & Simulate</Link>
        </div>
      ) : (
        <div className="grid gap-3">
          {drugs.map((drug) => (
            <Link key={drug.id} href={`/drugs/${drug.id}`}
              className="glass-card p-5 flex items-center justify-between hover:bg-[#222845] transition-colors group">
              <div>
                <h3 className="font-bold text-white group-hover:text-blue-300 transition-colors">{drug.name}</h3>
                <div className="flex items-center gap-3 mt-1 text-sm text-slate-500">
                  {drug.drug_class && <span className="px-2 py-0.5 rounded bg-slate-800">{drug.drug_class}</span>}
                  {drug.molecular_weight && <span>MW: {drug.molecular_weight} g/mol</span>}
                </div>
              </div>
              <span className="text-slate-600 group-hover:text-slate-400 transition-colors">→</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
