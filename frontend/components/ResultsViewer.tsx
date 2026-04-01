'use client';

import { useMemo } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart,
} from 'recharts';
import type { SimulationResult } from '@/lib/types';

interface ResultsViewerProps {
  result: SimulationResult;
  profileName?: string;
}

export default function ResultsViewer({ result, profileName }: ResultsViewerProps) {
  const chartData = useMemo(() => {
    return result.time_hr.map((t, i) => ({
      time: parseFloat(t.toFixed(2)),
      concentration: parseFloat(result.concentration_ug_mL[i].toFixed(4)),
    }));
  }, [result]);

  const exportCSV = () => {
    const header = 'Time (hr),Concentration (µg/mL)\n';
    const rows = chartData.map((d) => `${d.time},${d.concentration}`).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pk_results.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const params = [
    { label: 'Cmax', value: result.Cmax.toFixed(3), unit: 'µg/mL', desc: 'Peak plasma concentration' },
    { label: 'Tmax', value: result.Tmax.toFixed(2), unit: 'hr', desc: 'Time to peak' },
    { label: 'AUC', value: result.AUC.toFixed(2), unit: 'µg·hr/mL', desc: 'Total exposure' },
    { label: 'T½', value: result.T_half.toFixed(2), unit: 'hr', desc: 'Elimination half-life' },
  ];

  return (
    <div className="space-y-6">
      {/* PK Parameters Table */}
      <div className="glass-card p-6">
        <h3 className="text-lg font-bold text-white mb-4">📊 Pharmacokinetic Parameters</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {params.map((p) => (
            <div key={p.label} className="bg-slate-900/60 rounded-xl p-4 text-center">
              <div className="text-2xl font-bold gradient-text">{p.value}</div>
              <div className="text-xs text-slate-500 mt-1">{p.unit}</div>
              <div className="text-sm font-semibold text-slate-300 mt-2">{p.label}</div>
              <div className="text-xs text-slate-600">{p.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Concentration-Time Chart */}
      <div className="glass-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-bold text-white">📈 Concentration–Time Curve</h3>
          <button onClick={exportCSV} className="btn-secondary text-sm py-2 px-4">
            📥 Export CSV
          </button>
        </div>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 10, right: 30, left: 10, bottom: 10 }}>
              <defs>
                <linearGradient id="colorConc" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.3} />
                  <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="time"
                label={{ value: 'Time (hr)', position: 'insideBottom', offset: -5, style: { fill: '#94a3b8', fontSize: 12 } }}
                stroke="#334155"
                tick={{ fill: '#64748b', fontSize: 11 }}
              />
              <YAxis
                label={{ value: 'Conc (µg/mL)', angle: -90, position: 'insideLeft', offset: 5, style: { fill: '#94a3b8', fontSize: 12 } }}
                stroke="#334155"
                tick={{ fill: '#64748b', fontSize: 11 }}
              />
              <Tooltip
                contentStyle={{ backgroundColor: '#1a1f35', border: '1px solid #334155', borderRadius: '12px', color: '#f1f5f9' }}
                labelStyle={{ color: '#94a3b8' }}
                formatter={(value: number) => [`${value.toFixed(4)} µg/mL`, 'Concentration']}
                labelFormatter={(label: number) => `Time: ${label} hr`}
              />
              <Area type="monotone" dataKey="concentration" stroke="#3b82f6" fill="url(#colorConc)" strokeWidth={2} />
              <Line type="monotone" dataKey="concentration" stroke="#3b82f6" dot={false} strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Population Context + Model Watermark */}
      <div className="flex flex-col md:flex-row gap-4">
        {profileName && (
          <div className="glass-card p-4 flex-1 bg-gradient-to-r from-teal-900/10 to-transparent border border-teal-800/30">
            <div className="text-xs text-slate-500 uppercase tracking-wider mb-1">Population Profile Used</div>
            <div className="text-teal-400 font-semibold">{profileName.replace(/_/g, ' ')}</div>
          </div>
        )}
        <div className="glass-card p-4 flex-1 bg-gradient-to-r from-amber-900/10 to-transparent border border-amber-800/30">
          <div className="text-xs text-slate-500 uppercase tracking-wider mb-1">Model Version</div>
          <div className="text-amber-400 font-semibold text-sm">
            {result.model} {result.note && `— ${result.note}`}
          </div>
        </div>
      </div>
    </div>
  );
}
