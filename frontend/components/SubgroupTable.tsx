'use client';

import type { PopulationPKResult } from '@/lib/types';

interface SubgroupTableProps {
  result: PopulationPKResult;
}

export default function SubgroupTable({ result }: SubgroupTableProps) {
  const meanCmax = result.Cmax_mean || 1;
  const rows = Object.keys({ ...result.subgroup_Cmax, ...result.subgroup_AUC }).map((key) => ({
    name: key,
    cmax: result.subgroup_Cmax[key],
    auc: result.subgroup_AUC[key],
    deltaPct: result.subgroup_Cmax[key] ? (((result.subgroup_Cmax[key] / meanCmax) - 1) * 100) : 0,
  }));

  return (
    <div className="glass-card overflow-hidden">
      <div className="border-b border-slate-800 px-6 py-4">
        <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Subgroups</p>
        <h3 className="mt-2 text-xl font-semibold text-white">Exposure by Indian Subgroup</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm text-slate-300">
          <thead className="bg-slate-950/40 text-xs uppercase tracking-[0.2em] text-slate-500">
            <tr>
              <th className="px-6 py-3">Subgroup</th>
              <th className="px-6 py-3">Median Cmax</th>
              <th className="px-6 py-3">Median AUC</th>
              <th className="px-6 py-3">Vs Mean Delta</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name} className="border-t border-slate-800/70">
                <td className="px-6 py-4 font-medium text-white">{row.name.replaceAll('_', ' ')}</td>
                <td className="px-6 py-4">{row.cmax?.toFixed(2) ?? 'n/a'}</td>
                <td className="px-6 py-4">{row.auc?.toFixed(2) ?? 'n/a'}</td>
                <td className={`px-6 py-4 ${row.deltaPct > 25 ? 'text-rose-300' : row.deltaPct > 10 ? 'text-amber-300' : 'text-emerald-300'}`}>
                  {row.deltaPct.toFixed(1)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

