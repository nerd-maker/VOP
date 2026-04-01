'use client';

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import type { ComparisonResponse } from '@/lib/types';

interface ComparisonChartProps {
  comparison: ComparisonResponse;
}

const linePalette = ['#38bdf8', '#34d399', '#f59e0b', '#f472b6', '#a78bfa', '#fb7185'];

export default function ComparisonChart({ comparison }: ComparisonChartProps) {
  const runEntries = Object.entries(comparison.pk_curves ?? {});
  const maxLength = Math.max(0, ...runEntries.map(([, curve]) => curve.time_hr.length));

  const chartData = Array.from({ length: maxLength }, (_, index) => {
    const row: Record<string, number | string> = {
      time: runEntries[0]?.[1].time_hr[index] ?? index,
    };
    for (const [runId, curve] of runEntries) {
      row[runId] = curve.concentration_ug_mL[index] ?? 0;
    }
    return row;
  });

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Overlay Analysis</p>
          <h3 className="mt-2 text-xl font-semibold text-white">Batch Comparison Curves</h3>
        </div>
      </div>

      <div className="mt-6 h-[380px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 12, right: 24, left: 8, bottom: 12 }}>
            <CartesianGrid stroke="#243042" strokeDasharray="4 4" />
            <XAxis dataKey="time" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#08111f',
                border: '1px solid #334155',
                borderRadius: '16px',
                color: '#e2e8f0',
              }}
            />
            <Legend />
            {runEntries.map(([runId], index) => (
              <Line
                key={runId}
                type="monotone"
                dataKey={runId}
                stroke={linePalette[index % linePalette.length]}
                strokeWidth={2.2}
                dot={false}
                name={`Run ${runId.slice(0, 8)}`}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
