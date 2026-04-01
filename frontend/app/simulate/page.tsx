'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import DrugInputForm from '@/components/DrugInputForm';
import PopulationSelector from '@/components/PopulationSelector';
import SpeciesSelector from '@/components/SpeciesSelector';
import { drugApi, simulationApi } from '@/lib/api';
import type { DrugCreate } from '@/lib/types';

export default function SimulatePage() {
  const router = useRouter();
  const [step, setStep] = useState<'drug' | 'config' | 'dispatching'>('drug');
  const [drugId, setDrugId] = useState('');
  const [populationId, setPopulationId] = useState('');
  const [species, setSpecies] = useState('human_indian');
  const [doseMg, setDoseMg] = useState(100);
  const [adminRoute, setAdminRoute] = useState('oral');
  const [durationHr, setDurationHr] = useState(24);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleDrugSubmit = async (data: DrugCreate) => {
    setIsLoading(true);
    try {
      const res = await drugApi.create(data);
      setDrugId(res.data.id);
      setStep('config');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create drug');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDispatch = async () => {
    setIsLoading(true);
    setError('');
    try {
      const res = await simulationApi.dispatch({
        drug_id: drugId,
        population_id: populationId || undefined,
        species,
        dose_mg: doseMg,
        admin_route: adminRoute,
        duration_hr: durationHr,
      });
      router.push(`/simulate/${res.data.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to dispatch simulation');
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold text-white mb-2">🧬 New Simulation</h1>
      <p className="text-slate-400 mb-8">
        {step === 'drug' ? 'Step 1: Enter drug properties' : 'Step 2: Configure simulation parameters'}
      </p>

      {error && (
        <div className="mb-6 p-4 rounded-xl bg-rose-900/20 border border-rose-800/40 text-rose-400 text-sm">
          {error}
        </div>
      )}

      {step === 'drug' && (
        <DrugInputForm onSubmit={handleDrugSubmit} isLoading={isLoading} />
      )}

      {step === 'config' && (
        <div className="space-y-6">
          <div className="glass-card p-4 bg-emerald-900/10 border border-emerald-800/30">
            <span className="text-emerald-400 text-sm font-medium">✅ Drug created successfully</span>
          </div>

          <div className="glass-card p-8 space-y-8">
            <SpeciesSelector value={species} onChange={setSpecies} />

            {species === 'human_indian' && (
              <PopulationSelector value={populationId} onChange={setPopulationId} />
            )}

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="label-text">Dose (mg)</label>
                <input type="number" className="input-field" min={1} max={5000}
                  value={doseMg} onChange={(e) => setDoseMg(Number(e.target.value))} />
              </div>
              <div>
                <label className="label-text">Admin Route</label>
                <select className="input-field" value={adminRoute} onChange={(e) => setAdminRoute(e.target.value)}>
                  {['oral', 'iv', 'im', 'transdermal'].map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label-text">Duration (hr)</label>
                <input type="number" className="input-field" min={1} max={720}
                  value={durationHr} onChange={(e) => setDurationHr(Number(e.target.value))} />
              </div>
            </div>

            <button onClick={handleDispatch} disabled={isLoading} className="btn-primary w-full text-lg py-4">
              {isLoading ? '⏳ Dispatching...' : '🚀 Run Simulation'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
