'use client';

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import type { PopulationPKResult } from '@/lib/types';

interface PopulationPKChartProps {
  result: PopulationPKResult;
}

function buildHistogram(values: number[], bins = 12) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const width = (max - min) / bins || 1;
  return Array.from({ length: bins }, (_, index) => {
    const lower = min + (index * width);
    const upper = lower + width;
    const count = values.filter((value) => (index === bins - 1 ? value >= lower && value <= upper : value >= lower && value < upper)).length;
    return { label: `${lower.toFixed(1)}-${upper.toFixed(1)}`, count };
  });
}

export default function PopulationPKChart({ result }: PopulationPKChartProps) {
  const curveData = result.mean_concentration_time_curve.time_hr.map((time, index) => ({
    time,
    mean: result.mean_concentration_time_curve.conc_mean[index],
    p5: result.mean_concentration_time_curve.conc_p5[index],
    p95: result.mean_concentration_time_curve.conc_p95[index],
  }));
  const histogramData = buildHistogram(result.Cmax_distribution);
  const subgroupData = Object.entries(result.subgroup_Cmax).map(([name, value]) => ({
    name: name.replaceAll('_', ' '),
    value,
    fill: value > result.Cmax_mean * 1.5 ? '#ef4444' : value > result.Cmax_mean * 1.25 ? '#f59e0b' : '#10b981',
  }));

  return (
    <div className="space-y-8">
      <div className="glass-card p-6">
        <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Population PK</p>
        <h3 className="mt-2 text-xl font-semibold text-white">Mean Curve with P5-P95 Band</h3>
        <div className="mt-6 h-80">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={curveData}>
              <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
              <XAxis dataKey="time" stroke="#94a3b8" />
              <YAxis stroke="#94a3b8" />
              <Tooltip />
              <Legend />
              <Area type="monotone" dataKey="p95" stroke="transparent" fill="#1d4ed8" fillOpacity={0.15} name="P95" />
              <Area type="monotone" dataKey="p5" stroke="transparent" fill="#020617" fillOpacity={1} name="P5 mask" />
              <Area type="monotone" dataKey="mean" stroke="#60a5fa" fill="#60a5fa" fillOpacity={0.15} name="Mean" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid gap-8 xl:grid-cols-2">
        <div className="glass-card p-6">
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Cmax Distribution</p>
          <h3 className="mt-2 text-xl font-semibold text-white">Histogram</h3>
          <div className="mt-6 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={histogramData}>
                <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
                <XAxis dataKey="label" stroke="#94a3b8" angle={-20} textAnchor="end" height={60} interval={0} />
                <YAxis stroke="#94a3b8" />
                <Tooltip />
                <Bar dataKey="count" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-6">
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Subgroup Comparison</p>
          <h3 className="mt-2 text-xl font-semibold text-white">Median Cmax by Subgroup</h3>
          <div className="mt-6 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={subgroupData} layout="vertical">
                <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
                <XAxis type="number" stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" stroke="#94a3b8" width={110} />
                <Tooltip />
                <Bar dataKey="value">
                  {subgroupData.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

