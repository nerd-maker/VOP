'use client';

import { useEffect, useState } from 'react';
import { populationApi } from '@/lib/api';
import type { PopulationListItem, PopulationProfile } from '@/lib/types';

interface PopulationSelectorProps {
  value?: string;
  onChange: (profileId: string) => void;
}

/** Western baseline values for comparison highlighting */
const WESTERN_DEFAULTS = {
  mean_body_weight_kg: 70,
  cyp2c19_pm_freq: 0.03,
  cyp3a5_expressor_freq: 0.25,
  nat2_slow_acetylator_freq: 0.40,
  mean_gfr_mL_min: 105,
  ckd_prevalence_fraction: 0.10,
};

export default function PopulationSelector({ value, onChange }: PopulationSelectorProps) {
  const [profiles, setProfiles] = useState<PopulationListItem[]>([]);
  const [selected, setSelected] = useState<PopulationProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    populationApi.list().then((res) => {
      setProfiles(res.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const handleSelect = async (id: string) => {
    onChange(id);
    try {
      const { data } = await populationApi.get(id);
      setSelected(data);
    } catch { setSelected(null); }
  };

  const diffPercent = (indian: number, western: number): string => {
    const pct = ((indian - western) / western) * 100;
    return `${pct >= 0 ? '+' : ''}${pct.toFixed(0)}%`;
  };

  const isDiffSignificant = (indian: number, western: number): boolean => {
    return Math.abs((indian - western) / western) > 0.2;
  };

  if (loading) {
    return <div className="glass-card p-6 animate-pulse"><div className="h-10 bg-slate-800 rounded-xl" /></div>;
  }

  return (
    <div className="space-y-4">
      {/* Dropdown */}
      <div>
        <label className="label-text">Indian Population Profile</label>
        <select
          className="input-field"
          value={value || ''}
          onChange={(e) => handleSelect(e.target.value)}
        >
          <option value="">Select population profile...</option>
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>
              {p.profile_name.replace(/_/g, ' ')} — {p.state} ({p.sex}, {p.age_group?.replace(/_/g, ' ')})
            </option>
          ))}
        </select>
      </div>

      {/* Summary card — the MARKETING MESSAGE */}
      {selected && (
        <div className="glass-card p-6 border border-teal-800/40 bg-gradient-to-br from-teal-900/10 to-transparent">
          <div className="flex items-center gap-2 mb-4">
            <span className="text-lg">🇮🇳</span>
            <h4 className="font-bold text-teal-400">
              {selected.profile_name.replace(/_/g, ' ')}
            </h4>
            {selected.confidence_score && (
              <span className="ml-auto text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">
                Confidence: {(selected.confidence_score * 100).toFixed(0)}%
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            {[
              {
                label: 'Body Weight',
                value: `${selected.mean_body_weight_kg} kg`,
                western: `${WESTERN_DEFAULTS.mean_body_weight_kg} kg`,
                diff: diffPercent(selected.mean_body_weight_kg!, WESTERN_DEFAULTS.mean_body_weight_kg),
                important: isDiffSignificant(selected.mean_body_weight_kg!, WESTERN_DEFAULTS.mean_body_weight_kg),
              },
              {
                label: 'CYP2C19 Poor Met.',
                value: `${((selected.cyp2c19_pm_freq || 0) * 100).toFixed(0)}%`,
                western: `${(WESTERN_DEFAULTS.cyp2c19_pm_freq * 100).toFixed(0)}%`,
                diff: diffPercent(selected.cyp2c19_pm_freq || 0, WESTERN_DEFAULTS.cyp2c19_pm_freq),
                important: isDiffSignificant(selected.cyp2c19_pm_freq || 0, WESTERN_DEFAULTS.cyp2c19_pm_freq),
              },
              {
                label: 'CYP3A5 Expressers',
                value: `${((selected.cyp3a5_expressor_freq || 0) * 100).toFixed(0)}%`,
                western: `${(WESTERN_DEFAULTS.cyp3a5_expressor_freq * 100).toFixed(0)}%`,
                diff: diffPercent(selected.cyp3a5_expressor_freq || 0, WESTERN_DEFAULTS.cyp3a5_expressor_freq),
                important: isDiffSignificant(selected.cyp3a5_expressor_freq || 0, WESTERN_DEFAULTS.cyp3a5_expressor_freq),
              },
              {
                label: 'NAT2 Slow Acetyl.',
                value: `${((selected.nat2_slow_acetylator_freq || 0) * 100).toFixed(0)}%`,
                western: `${(WESTERN_DEFAULTS.nat2_slow_acetylator_freq * 100).toFixed(0)}%`,
                diff: diffPercent(selected.nat2_slow_acetylator_freq || 0, WESTERN_DEFAULTS.nat2_slow_acetylator_freq),
                important: isDiffSignificant(selected.nat2_slow_acetylator_freq || 0, WESTERN_DEFAULTS.nat2_slow_acetylator_freq),
              },
              {
                label: 'Mean GFR',
                value: `${selected.mean_gfr_mL_min} mL/min`,
                western: `${WESTERN_DEFAULTS.mean_gfr_mL_min} mL/min`,
                diff: diffPercent(selected.mean_gfr_mL_min || 0, WESTERN_DEFAULTS.mean_gfr_mL_min),
                important: isDiffSignificant(selected.mean_gfr_mL_min || 0, WESTERN_DEFAULTS.mean_gfr_mL_min),
              },
              {
                label: 'CKD Prevalence',
                value: `${((selected.ckd_prevalence_fraction || 0) * 100).toFixed(0)}%`,
                western: `${(WESTERN_DEFAULTS.ckd_prevalence_fraction * 100).toFixed(0)}%`,
                diff: diffPercent(selected.ckd_prevalence_fraction || 0, WESTERN_DEFAULTS.ckd_prevalence_fraction),
                important: isDiffSignificant(selected.ckd_prevalence_fraction || 0, WESTERN_DEFAULTS.ckd_prevalence_fraction),
              },
            ].map((row) => (
              <div key={row.label}
                className={`flex items-center justify-between p-3 rounded-lg ${
                  row.important ? 'bg-amber-900/20 border border-amber-800/40' : 'bg-slate-900/50'
                }`}>
                <span className="text-slate-300">{row.label}</span>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-emerald-400">{row.value}</span>
                  <span className="text-slate-600 text-xs">vs {row.western}</span>
                  <span className={`text-xs font-mono ${row.important ? 'text-amber-400' : 'text-slate-500'}`}>
                    ({row.diff})
                  </span>
                </div>
              </div>
            ))}
          </div>

          <p className="text-xs text-slate-500 mt-4">
            Sources: {selected.data_sources?.join(', ')}
          </p>
        </div>
      )}
    </div>
  );
}
