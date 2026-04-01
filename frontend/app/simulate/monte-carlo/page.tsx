'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';

import { drugVersionApi, populationApi, projectApi, simulationApi } from '@/lib/api';
import type { DrugVersion, PopulationListItem, ProjectListItem } from '@/lib/types';

export default function MonteCarloPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectListItem[]>([]);
  const [versions, setVersions] = useState<DrugVersion[]>([]);
  const [populations, setPopulations] = useState<PopulationListItem[]>([]);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    project_id: '',
    drug_version_id: '',
    population_profile_id: '',
    dose_mg: 300,
    admin_route: 'oral',
    duration_hr: 24,
    n_patients: 1000,
    seed: 42,
    tox_threshold_ug_mL: undefined as number | undefined,
    efficacy_threshold_ug_mL: undefined as number | undefined,
  });

  useEffect(() => {
    (async () => {
      try {
        const [{ data: projectData }, { data: populationData }] = await Promise.all([
          projectApi.list(),
          populationApi.list(),
        ]);
        setProjects(projectData);
        setPopulations(populationData);
        if (projectData[0]) {
          setForm((current) => ({ ...current, project_id: projectData[0].id, population_profile_id: populationData[0]?.id || '' }));
          const projectDetail = await projectApi.get(projectData[0].id);
          const versionResponses = await Promise.all(projectDetail.data.drugs.map((drug) => drugVersionApi.list(drug.id)));
          const allVersions = versionResponses.flatMap((response) => response.data);
          setVersions(allVersions);
          setForm((current) => ({ ...current, drug_version_id: allVersions[0]?.id || '' }));
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load Monte Carlo inputs');
      }
    })();
  }, []);

  const loadProjectVersions = async (projectId: string) => {
    const { data } = await projectApi.get(projectId);
    const versionResponses = await Promise.all(data.drugs.map((drug) => drugVersionApi.list(drug.id)));
    const allVersions = versionResponses.flatMap((response) => response.data);
    setVersions(allVersions);
    setForm((current) => ({ ...current, project_id: projectId, drug_version_id: allVersions[0]?.id || '' }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const { data } = await simulationApi.dispatchMonteCarlo(form);
      router.push(`/simulation-batches/${data.batch_id}/population`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to dispatch Monte Carlo batch');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12">
      <div className="mb-8">
        <Link href="/simulate" className="text-xs uppercase tracking-[0.25em] text-slate-500">Back to Simulate</Link>
        <h1 className="mt-3 text-4xl font-semibold text-white">Monte Carlo Population Simulation</h1>
        <p className="mt-3 text-sm text-slate-400">Dispatch 1000 virtual Indian patients through the PBPK engine and review the full PK distribution.</p>
      </div>

      {error && <div className="mb-6 rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}

      <form onSubmit={handleSubmit} className="glass-card grid gap-4 p-6 md:grid-cols-2">
        <div>
          <label className="label-text">Project</label>
          <select className="input-field" value={form.project_id} onChange={(e) => loadProjectVersions(e.target.value)}>
            {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label-text">Drug Version</label>
          <select className="input-field" value={form.drug_version_id} onChange={(e) => setForm((current) => ({ ...current, drug_version_id: e.target.value }))}>
            {versions.map((version) => <option key={version.id} value={version.id}>{version.parameters.version_note} (v{version.version_number})</option>)}
          </select>
        </div>
        <div>
          <label className="label-text">Population Profile</label>
          <select className="input-field" value={form.population_profile_id} onChange={(e) => setForm((current) => ({ ...current, population_profile_id: e.target.value }))}>
            {populations.map((population) => <option key={population.id} value={population.id}>{population.profile_name}</option>)}
          </select>
        </div>
        <div>
          <label className="label-text">Dose (mg)</label>
          <input type="number" className="input-field" value={form.dose_mg} onChange={(e) => setForm((current) => ({ ...current, dose_mg: Number(e.target.value) }))} />
        </div>
        <div>
          <label className="label-text">Patient Count</label>
          <select className="input-field" value={form.n_patients} onChange={(e) => setForm((current) => ({ ...current, n_patients: Number(e.target.value) }))}>
            {[100, 500, 1000].map((count) => <option key={count} value={count}>{count}</option>)}
          </select>
        </div>
        <div>
          <label className="label-text">Duration (hr)</label>
          <input type="number" className="input-field" value={form.duration_hr} onChange={(e) => setForm((current) => ({ ...current, duration_hr: Number(e.target.value) }))} />
        </div>
        <div>
          <label className="label-text">Toxicity Threshold (optional)</label>
          <input type="number" className="input-field" value={form.tox_threshold_ug_mL ?? ''} onChange={(e) => setForm((current) => ({ ...current, tox_threshold_ug_mL: e.target.value ? Number(e.target.value) : undefined }))} />
        </div>
        <div>
          <label className="label-text">Efficacy Threshold (optional)</label>
          <input type="number" className="input-field" value={form.efficacy_threshold_ug_mL ?? ''} onChange={(e) => setForm((current) => ({ ...current, efficacy_threshold_ug_mL: e.target.value ? Number(e.target.value) : undefined }))} />
        </div>
        <button className="btn-primary md:col-span-2" disabled={submitting}>
          {submitting ? 'Dispatching...' : 'Dispatch Monte Carlo Batch'}
        </button>
      </form>
    </div>
  );
}

