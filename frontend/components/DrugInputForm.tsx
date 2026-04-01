'use client';

import { useState } from 'react';
import type { DrugCreate } from '@/lib/types';

interface DrugInputFormProps {
  onSubmit: (data: DrugCreate) => Promise<void>;
  isLoading?: boolean;
}

export default function DrugInputForm({ onSubmit, isLoading }: DrugInputFormProps) {
  const [step, setStep] = useState(1);
  const [form, setForm] = useState<DrugCreate>({
    name: '',
    smiles: '',
    molecular_weight: 0,
    logP: 0,
    pKa: undefined,
    protein_binding: 50,
    cyp3a4_substrate: false,
    cyp2c19_substrate: false,
    cyp2d6_substrate: false,
    cyp3a5_substrate: false,
    nat2_substrate: false,
    pgp_substrate: false,
    drug_class: '',
    admin_routes: ['oral'],
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const updateField = <K extends keyof DrugCreate>(key: K, value: DrugCreate[K]) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    if (errors[key]) setErrors((prev) => ({ ...prev, [key]: '' }));
  };

  const toggleRoute = (route: string) => {
    setForm((prev) => ({
      ...prev,
      admin_routes: prev.admin_routes?.includes(route)
        ? prev.admin_routes.filter((r) => r !== route)
        : [...(prev.admin_routes || []), route],
    }));
  };

  const validateStep = (s: number): boolean => {
    const e: Record<string, string> = {};
    if (s === 1) {
      if (!form.name || form.name.length < 2) e.name = 'Drug name must be at least 2 characters';
      if (!form.molecular_weight || form.molecular_weight < 50 || form.molecular_weight > 2000)
        e.molecular_weight = 'MW must be 50–2000 g/mol';
      if (form.logP < -5 || form.logP > 10) e.logP = 'LogP must be -5 to 10';
    }
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleNext = () => { if (validateStep(step)) setStep((s) => s + 1); };
  const handleBack = () => setStep((s) => s - 1);
  const handleSubmit = async () => {
    if (validateStep(step)) await onSubmit(form);
  };

  const cypFlags = [
    { key: 'cyp3a4_substrate' as const, label: 'CYP3A4', badge: '' },
    { key: 'cyp2c19_substrate' as const, label: 'CYP2C19', badge: '⚠ HIGH PRIORITY for India' },
    { key: 'cyp2d6_substrate' as const, label: 'CYP2D6', badge: '' },
    { key: 'cyp3a5_substrate' as const, label: 'CYP3A5', badge: '⚠ 55% expressers in India' },
    { key: 'nat2_substrate' as const, label: 'NAT2', badge: '🔴 CRITICAL for TB drugs' },
    { key: 'pgp_substrate' as const, label: 'P-glycoprotein', badge: '' },
  ];

  const drugClasses = ['TB Drug', 'Antidiabetic', 'Cardiovascular', 'Antibiotic', 'CNS', 'Other'];
  const routes = ['oral', 'iv', 'im', 'transdermal', 'inhalation'];

  return (
    <div className="glass-card p-8">
      {/* Progress indicator */}
      <div className="flex items-center justify-center gap-2 mb-8">
        {[1, 2, 3].map((s) => (
          <div key={s} className="flex items-center gap-2">
            <div className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold transition-all
              ${step >= s ? 'bg-gradient-to-r from-blue-500 to-teal-500 text-white shadow-lg shadow-blue-900/30'
                         : 'bg-slate-800 text-slate-500 border border-slate-700'}`}>
              {s}
            </div>
            {s < 3 && <div className={`w-16 h-0.5 ${step > s ? 'bg-blue-500' : 'bg-slate-800'} transition-all`} />}
          </div>
        ))}
      </div>
      <div className="text-center text-sm text-slate-400 mb-8">
        {step === 1 && 'Basic Properties'}
        {step === 2 && 'CYP Substrate Flags'}
        {step === 3 && 'Classification & Routes'}
      </div>

      {/* Step 1: Basic Properties */}
      {step === 1 && (
        <div className="space-y-6">
          <div>
            <label className="label-text">Drug Name *</label>
            <input type="text" className="input-field" placeholder="e.g. Isoniazid"
              value={form.name} onChange={(e) => updateField('name', e.target.value)} />
            {errors.name && <p className="text-rose-400 text-xs mt-1">{errors.name}</p>}
          </div>
          <div>
            <label className="label-text">SMILES String
              <span className="text-slate-500 text-xs ml-2">(Optional — standard molecular notation)</span>
            </label>
            <textarea className="input-field h-20 resize-none font-mono text-sm"
              placeholder="e.g. c1ccnc(N)c1C(=O)NN" rows={2}
              value={form.smiles || ''} onChange={(e) => updateField('smiles', e.target.value || undefined)} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text">Molecular Weight (g/mol) *</label>
              <input type="number" className="input-field" placeholder="50–2000" step="0.01"
                value={form.molecular_weight || ''} onChange={(e) => updateField('molecular_weight', parseFloat(e.target.value))} />
              {errors.molecular_weight && <p className="text-rose-400 text-xs mt-1">{errors.molecular_weight}</p>}
            </div>
            <div>
              <label className="label-text">LogP
                <span className="text-slate-500 text-xs ml-1">(Lipophilicity)</span>
              </label>
              <input type="number" className="input-field" placeholder="-5 to 10" step="0.01"
                value={form.logP || ''} onChange={(e) => updateField('logP', parseFloat(e.target.value))} />
              {errors.logP && <p className="text-rose-400 text-xs mt-1">{errors.logP}</p>}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text">pKa
                <span className="text-slate-500 text-xs ml-1">(Acid dissociation constant)</span>
              </label>
              <input type="number" className="input-field" placeholder="Optional" step="0.01"
                value={form.pKa || ''} onChange={(e) => updateField('pKa', parseFloat(e.target.value) || undefined)} />
            </div>
            <div>
              <label className="label-text">Protein Binding (%) *</label>
              <div className="flex items-center gap-4">
                <input type="range" className="flex-1 accent-blue-500" min={0} max={100} step={1}
                  value={form.protein_binding} onChange={(e) => updateField('protein_binding', parseFloat(e.target.value))} />
                <span className="text-lg font-semibold text-blue-400 w-14 text-right">{form.protein_binding}%</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Step 2: CYP Substrate Flags */}
      {step === 2 && (
        <div className="space-y-4">
          <p className="text-sm text-slate-400 mb-4">
            Select which CYP enzymes metabolize this drug. Flags marked with ⚠ or 🔴 are
            <span className="text-amber-400 font-medium"> especially important for Indian population predictions</span>
            due to high allele frequency differences.
          </p>
          {cypFlags.map((f) => (
            <label key={f.key}
              className={`flex items-center gap-4 p-4 rounded-xl border cursor-pointer transition-all
                ${(form[f.key] as boolean) ? 'bg-blue-900/20 border-blue-700/60' : 'bg-slate-900/30 border-slate-800 hover:border-slate-700'}`}>
              <input type="checkbox" className="w-5 h-5 rounded accent-blue-500"
                checked={form[f.key] as boolean || false}
                onChange={(e) => updateField(f.key, e.target.checked)} />
              <div className="flex-1">
                <span className="text-white font-semibold">{f.label} substrate</span>
                {f.badge && (
                  <span className="ml-3 text-xs px-2 py-0.5 rounded-full bg-amber-900/40 text-amber-400 border border-amber-800/50">
                    {f.badge}
                  </span>
                )}
              </div>
            </label>
          ))}
        </div>
      )}

      {/* Step 3: Classification & Routes */}
      {step === 3 && (
        <div className="space-y-6">
          <div>
            <label className="label-text">Drug Class</label>
            <select className="input-field" value={form.drug_class || ''}
              onChange={(e) => updateField('drug_class', e.target.value)}>
              <option value="">Select class...</option>
              {drugClasses.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label-text">Administration Routes</label>
            <div className="flex flex-wrap gap-3">
              {routes.map((r) => (
                <button key={r} type="button"
                  onClick={() => toggleRoute(r)}
                  className={`px-4 py-2 rounded-xl text-sm font-medium capitalize transition-all
                    ${form.admin_routes?.includes(r)
                      ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/30'
                      : 'bg-slate-800 text-slate-400 hover:bg-slate-700 border border-slate-700'}`}>
                  {r}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="label-text">Therapeutic Area
              <span className="text-slate-500 text-xs ml-1">(Optional)</span>
            </label>
            <input type="text" className="input-field" placeholder="e.g. Tuberculosis, Diabetes"
              value={form.therapeutic_area || ''}
              onChange={(e) => updateField('therapeutic_area', e.target.value || undefined)} />
          </div>
        </div>
      )}

      {/* Navigation buttons */}
      <div className="flex justify-between mt-8 pt-6 border-t border-slate-800">
        {step > 1 ? (
          <button onClick={handleBack} className="btn-secondary">← Back</button>
        ) : <div />}
        {step < 3 ? (
          <button onClick={handleNext} className="btn-primary">Next →</button>
        ) : (
          <button onClick={handleSubmit} disabled={isLoading} className="btn-primary">
            {isLoading ? (
              <span className="flex items-center gap-2">
                <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Creating...
              </span>
            ) : '🧪 Create Drug'}
          </button>
        )}
      </div>
    </div>
  );
}
