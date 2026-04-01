'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';
import { useParams } from 'next/navigation';

import BridgingReport from '@/components/BridgingReport';
import { bridgingApi, drugVersionApi, populationApi, projectApi } from '@/lib/api';
import type { BridgingReportResponse, DrugVersion, PopulationListItem, ProjectDetail } from '@/lib/types';

export default function BridgingPage() {
  const params = useParams();
  const projectId = params.id as string;

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [versions, setVersions] = useState<DrugVersion[]>([]);
  const [populations, setPopulations] = useState<PopulationListItem[]>([]);
  const [report, setReport] = useState<BridgingReportResponse | null>(null);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    drug_version_id: '',
    population_profile_id: '',
    western_Cmax_ug_mL: 3.1,
    western_AUC_ug_hr_mL: 29.4,
    western_T_half_hr: 4.8,
    western_CL_L_hr: 5.1,
    western_Vd_L: 46,
    western_mean_bw_kg: 70,
    dose_mg: 100,
    admin_route: 'oral',
  });

  useEffect(() => {
    (async () => {
      try {
        const [{ data: projectData }, { data: populationData }] = await Promise.all([
          projectApi.get(projectId),
          populationApi.list(),
        ]);
        setProject(projectData);
        setPopulations(populationData);

        const versionResponses = await Promise.all(projectData.drugs.map((drug) => drugVersionApi.list(drug.id)));
        const flattened = versionResponses.flatMap((response) => response.data);
        setVersions(flattened);
        setForm((current) => ({
          ...current,
          drug_version_id: flattened[0]?.id || '',
          population_profile_id: populationData[0]?.id || '',
        }));
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load bridging workspace');
      }
    })();
  }, [projectId]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    try {
      const { data } = await bridgingApi.create(projectId, form);
      setReport(data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate bridging report');
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-12">
      <div className="mb-8 flex items-start justify-between gap-4">
        <div>
          <Link href={`/projects/${projectId}`} className="text-xs uppercase tracking-[0.25em] text-slate-500">Back to Workspace</Link>
          <h1 className="mt-3 text-4xl font-semibold text-white">{project?.name || 'Project'} Bridging</h1>
          <p className="mt-3 text-sm text-slate-400">Predict Indian PK from Western Phase I data with CDSCO-oriented interpretation.</p>
        </div>
      </div>

      {error && <div className="mb-6 rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}

      <form onSubmit={handleSubmit} className="glass-card mb-8 grid gap-4 p-6 md:grid-cols-2">
        <div>
          <label className="label-text">Drug Version</label>
          <select className="input-field" value={form.drug_version_id} onChange={(e) => setForm((current) => ({ ...current, drug_version_id: e.target.value }))}>
            {versions.map((version) => (
              <option key={version.id} value={version.id}>
                {version.parameters.version_note} (v{version.version_number})
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label-text">Population Profile</label>
          <select className="input-field" value={form.population_profile_id} onChange={(e) => setForm((current) => ({ ...current, population_profile_id: e.target.value }))}>
            {populations.map((population) => (
              <option key={population.id} value={population.id}>{population.profile_name}</option>
            ))}
          </select>
        </div>
        {[
          ['western_Cmax_ug_mL', 'Western Cmax'],
          ['western_AUC_ug_hr_mL', 'Western AUC'],
          ['western_T_half_hr', 'Western T1/2'],
          ['western_CL_L_hr', 'Western CL'],
          ['western_Vd_L', 'Western Vd'],
          ['dose_mg', 'Dose (mg)'],
        ].map(([key, label]) => (
          <div key={key}>
            <label className="label-text">{label}</label>
            <input
              type="number"
              step="0.1"
              className="input-field"
              value={form[key as keyof typeof form] as number}
              onChange={(e) => setForm((current) => ({ ...current, [key]: Number(e.target.value) }))}
            />
          </div>
        ))}
        <button className="btn-primary md:col-span-2">Generate Bridging Report</button>
      </form>

      {report && <BridgingReport report={report} />}
    </div>
  );
}

