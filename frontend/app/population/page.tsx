'use client';

import { useEffect, useState } from 'react';
import { populationApi } from '@/lib/api';
import type { PopulationListItem, PopulationProfile } from '@/lib/types';

export default function PopulationPage() {
  const [profiles, setProfiles] = useState<PopulationListItem[]>([]);
  const [selected, setSelected] = useState<PopulationProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ region: '', sex: '' });

  useEffect(() => {
    const params: Record<string, string> = {};
    if (filters.region) params.region = filters.region;
    if (filters.sex) params.sex = filters.sex;
    populationApi.list(params).then((res) => {
      setProfiles(res.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [filters]);

  const selectProfile = async (id: string) => {
    try {
      const { data } = await populationApi.get(id);
      setSelected(data);
    } catch { /* ignore */ }
  };

  const regions = ['North', 'South', 'East', 'West'];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold text-white mb-2">👥 Indian Population Explorer</h1>
      <p className="text-slate-400 mb-8">
        Browse India-specific physiological and pharmacogenomic profiles sourced from IndiGen, NFHS-5
      </p>

      {/* Filters */}
      <div className="flex gap-3 mb-6 flex-wrap">
        <select className="input-field w-40" value={filters.region}
          onChange={(e) => setFilters((f) => ({ ...f, region: e.target.value }))}>
          <option value="">All Regions</option>
          {regions.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <select className="input-field w-40" value={filters.sex}
          onChange={(e) => setFilters((f) => ({ ...f, sex: e.target.value }))}>
          <option value="">All Sexes</option>
          <option value="male">Male</option>
          <option value="female">Female</option>
        </select>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {/* Profile list */}
        <div className="md:col-span-1 space-y-2">
          {loading ? (
            [1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="glass-card p-4 animate-pulse"><div className="h-5 bg-slate-800 rounded w-40" /></div>
            ))
          ) : profiles.map((p) => (
            <button key={p.id} onClick={() => selectProfile(p.id)}
              className={`w-full text-left glass-card p-4 transition-all hover:bg-[#222845]
                ${selected?.id === p.id ? 'border-blue-600 bg-blue-900/10' : ''}`}>
              <div className="font-semibold text-white text-sm">{p.profile_name.replace(/_/g, ' ')}</div>
              <div className="flex items-center gap-2 mt-1 text-xs text-slate-500">
                <span>{p.state}</span>
                <span>·</span>
                <span>{p.sex}</span>
                <span>·</span>
                <span>{p.mean_body_weight_kg}kg</span>
                {p.confidence_score && (
                  <span className="ml-auto text-blue-400">{(p.confidence_score * 100).toFixed(0)}%</span>
                )}
              </div>
            </button>
          ))}
        </div>

        {/* Profile detail */}
        <div className="md:col-span-2">
          {selected ? (
            <div className="glass-card p-6 space-y-6">
              <div>
                <h2 className="text-xl font-bold text-white">
                  {selected.profile_name.replace(/_/g, ' ')}
                </h2>
                <div className="text-sm text-slate-500 mt-1">
                  {selected.state} · {selected.region} India · {selected.age_group?.replace(/_/g, ' ')} · {selected.sex}
                </div>
              </div>

              {/* Body Composition */}
              <div>
                <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-3">Body Composition</h3>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    { label: 'Weight', value: `${selected.mean_body_weight_kg} kg` },
                    { label: 'BMI', value: `${selected.mean_bmi}` },
                    { label: 'Body Fat', value: `${selected.mean_body_fat_percent}%` },
                    { label: 'Lean Mass', value: `${selected.mean_lean_body_mass_kg} kg` },
                    { label: 'TBW', value: `${selected.mean_total_body_water_L} L` },
                    { label: 'VFI', value: `${selected.mean_visceral_fat_index}` },
                  ].map((item) => (
                    <div key={item.label} className="bg-slate-900/50 p-3 rounded-lg text-center">
                      <div className="text-lg font-bold text-white">{item.value}</div>
                      <div className="text-xs text-slate-500">{item.label}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* CYP Alleles */}
              <div>
                <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-3">CYP Enzyme Allele Frequencies</h3>
                <div className="space-y-2">
                  {[
                    { label: 'CYP2C19 *2', value: selected.cyp2c19_star2_freq, warn: true },
                    { label: 'CYP2C19 PM', value: selected.cyp2c19_pm_freq, warn: true },
                    { label: 'CYP3A5 Expressers', value: selected.cyp3a5_expressor_freq, warn: true },
                    { label: 'NAT2 Slow Acetyl.', value: selected.nat2_slow_acetylator_freq, warn: true },
                    { label: 'CYP2D6 *10', value: selected.cyp2d6_star10_freq },
                    { label: 'CYP2D6 PM', value: selected.cyp2d6_pm_freq },
                  ].map((item) => (
                    <div key={item.label} className={`flex items-center justify-between p-3 rounded-lg
                      ${item.warn ? 'bg-amber-900/10 border border-amber-900/30' : 'bg-slate-900/30'}`}>
                      <span className="text-sm text-slate-300">{item.label}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 h-2 bg-slate-800 rounded-full overflow-hidden">
                          <div className={`h-full rounded-full ${item.warn ? 'bg-amber-500' : 'bg-blue-500'}`}
                            style={{ width: `${(item.value || 0) * 100}%` }} />
                        </div>
                        <span className={`text-sm font-mono ${item.warn ? 'text-amber-400' : 'text-blue-400'}`}>
                          {((item.value || 0) * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* GI + Renal */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-3">GI Parameters</h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between"><span className="text-slate-500">Gastric pH</span><span className="text-white">{selected.gastric_pH_fasted}</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Emptying Time</span><span className="text-white">{selected.gastric_emptying_time_min} min</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Transit Time</span><span className="text-white">{selected.intestinal_transit_time_hr} hr</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">P-gp Level</span><span className="text-white">{selected.pgp_expression_level}</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Diet Type</span><span className="text-white">{selected.diet_type?.replace(/_/g, ' ')}</span></div>
                  </div>
                </div>
                <div>
                  <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-3">Renal & Cardiac</h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between"><span className="text-slate-500">GFR</span><span className="text-white">{selected.mean_gfr_mL_min} mL/min</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">CKD Prev.</span><span className="text-white">{((selected.ckd_prevalence_fraction || 0) * 100).toFixed(0)}%</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Cardiac Output</span><span className="text-white">{selected.mean_cardiac_output_L_min} L/min</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Hepatic Flow</span><span className="text-white">{selected.mean_hepatic_blood_flow_mL_min} mL/min</span></div>
                    <div className="flex justify-between"><span className="text-slate-500">Albumin</span><span className="text-white">{selected.albumin_g_dL} g/dL</span></div>
                  </div>
                </div>
              </div>

              {/* Sources */}
              <div className="text-xs text-slate-600">
                <span className="font-medium">Sources:</span> {selected.data_sources?.join(', ')}
              </div>
            </div>
          ) : (
            <div className="glass-card p-12 text-center">
              <div className="text-6xl mb-4">👈</div>
              <h3 className="text-lg font-bold text-slate-400">Select a Profile</h3>
              <p className="text-slate-600 mt-1">Click a profile to view its full India-specific parameters</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
