'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useMemo, useState } from 'react';
import { useParams } from 'next/navigation';

import ADMETPanel from '@/components/ADMETPanel';
import ComparisonChart from '@/components/ComparisonChart';
import DrugInputForm from '@/components/DrugInputForm';
import InsightPanel from '@/components/InsightPanel';
import SpeciesTranslationPanel from '@/components/SpeciesTranslationPanel';
import { admetApi, batchApi, comparisonApi, drugApi, drugVersionApi, populationApi, projectApi, translationApi } from '@/lib/api';
import type {
  ADMETPredictionResponse,
  ComparisonResponse,
  Drug,
  DrugCreate,
  DrugVersion,
  PopulationListItem,
  ProjectDetail,
  SimulationBatch,
  TranslationResponse,
} from '@/lib/types';

type VersionFormState = DrugCreate & {
  changelog: string;
  oral_bioavailability?: number;
  renal_fraction: number;
  version_note: string;
};

const defaultVersionForm: VersionFormState = {
  name: '',
  smiles: '',
  molecular_weight: 0,
  logP: 0,
  pKa: undefined,
  protein_binding: 0,
  cyp3a4_substrate: false,
  cyp2c19_substrate: false,
  cyp2d6_substrate: false,
  cyp3a5_substrate: false,
  nat2_substrate: false,
  pgp_substrate: false,
  drug_class: '',
  therapeutic_area: '',
  admin_routes: ['oral'],
  changelog: '',
  oral_bioavailability: undefined,
  renal_fraction: 0.3,
  version_note: '',
};

const speciesOptions = ['human_indian', 'human_western', 'rat_wistar', 'rabbit_nzw'];

export default function ProjectWorkspacePage() {
  const params = useParams();
  const projectId = params.id as string;

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [selectedDrugId, setSelectedDrugId] = useState('');
  const [selectedDrug, setSelectedDrug] = useState<Drug | null>(null);
  const [versions, setVersions] = useState<DrugVersion[]>([]);
  const [activeBatch, setActiveBatch] = useState<SimulationBatch | null>(null);
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [populations, setPopulations] = useState<PopulationListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [versionForm, setVersionForm] = useState<VersionFormState>(defaultVersionForm);
  const [versionSubmitting, setVersionSubmitting] = useState(false);
  const [batchSubmitting, setBatchSubmitting] = useState(false);
  const [batchName, setBatchName] = useState('');
  const [batchType, setBatchType] = useState('population_comparison');
  const [selectedVersionId, setSelectedVersionId] = useState('');
  const [selectedPopulationIds, setSelectedPopulationIds] = useState<string[]>([]);
  const [selectedSpecies, setSelectedSpecies] = useState<string[]>(['human_indian']);
  const [doseInput, setDoseInput] = useState('50,100');
  const [adminRoute, setAdminRoute] = useState('oral');
  const [durationHr, setDurationHr] = useState(24);
  const [selectedRunIds, setSelectedRunIds] = useState<string[]>([]);
  const [admetPrediction, setAdmetPrediction] = useState<ADMETPredictionResponse | null>(null);
  const [translationResult, setTranslationResult] = useState<TranslationResponse | null>(null);

  const applyDrugToVersionForm = (drugData: Drug, versionData?: DrugVersion) => {
    setVersionForm({
      name: drugData.name,
      smiles: versionData?.parameters.smiles || drugData.smiles || '',
      molecular_weight: versionData?.parameters.molecular_weight ?? drugData.molecular_weight ?? 0,
      logP: versionData?.parameters.logP ?? drugData.logP ?? 0,
      pKa: versionData?.parameters.pKa ?? drugData.pKa,
      protein_binding: (versionData?.parameters.protein_binding_fraction ?? ((drugData.protein_binding ?? 0) / 100)) * 100,
      cyp3a4_substrate: versionData?.parameters.cyp_substrates.cyp3a4 ?? drugData.cyp3a4_substrate,
      cyp2c19_substrate: versionData?.parameters.cyp_substrates.cyp2c19 ?? drugData.cyp2c19_substrate,
      cyp2d6_substrate: drugData.cyp2d6_substrate,
      cyp3a5_substrate: versionData?.parameters.cyp_substrates.cyp3a5 ?? drugData.cyp3a5_substrate,
      nat2_substrate: versionData?.parameters.cyp_substrates.nat2 ?? drugData.nat2_substrate,
      pgp_substrate: versionData?.parameters.cyp_substrates.pgp ?? drugData.pgp_substrate,
      drug_class: drugData.drug_class,
      therapeutic_area: drugData.therapeutic_area,
      admin_routes: versionData?.parameters.admin_routes ?? drugData.admin_routes ?? ['oral'],
      changelog: '',
      oral_bioavailability: versionData?.parameters.oral_bioavailability ?? undefined,
      renal_fraction: versionData?.parameters.renal_fraction ?? 0.3,
      version_note: versionData?.parameters.version_note ?? '',
    });
  };

  const refreshProject = async (preferredBatchId?: string) => {
    const [{ data: projectData }, { data: populationData }] = await Promise.all([
      projectApi.get(projectId),
      populationApi.list(),
    ]);
    setProject(projectData);
    setPopulations(populationData);

    const nextDrugId = selectedDrugId || projectData.drugs[0]?.id || '';
    if (nextDrugId) {
      setSelectedDrugId(nextDrugId);
    }

    const nextBatchId = preferredBatchId || activeBatch?.id || projectData.batches[0]?.id;
    if (nextBatchId) {
      const { data: batchData } = await batchApi.get(nextBatchId);
      setActiveBatch(batchData);
    } else {
      setActiveBatch(null);
    }
  };

  useEffect(() => {
    (async () => {
      try {
        await refreshProject();
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load project workspace');
      } finally {
        setLoading(false);
      }
    })();
  }, [projectId]);

  useEffect(() => {
    if (!selectedDrugId) {
      setSelectedDrug(null);
      setVersions([]);
      setSelectedVersionId('');
      setVersionForm(defaultVersionForm);
      setAdmetPrediction(null);
      return;
    }

    (async () => {
      try {
        const [{ data: drugData }, { data: versionData }] = await Promise.all([
          drugApi.get(selectedDrugId),
          drugVersionApi.list(selectedDrugId),
        ]);
        setSelectedDrug(drugData);
        setVersions(versionData);
        setSelectedVersionId((current) => current || versionData[0]?.id || '');
        applyDrugToVersionForm(drugData, versionData[0]);
        if (versionData[0]?.parameters.admet) {
          setAdmetPrediction({
            ...versionData[0].parameters.admet,
            india_risk_summary: {
              highest_severity: versionData[0].parameters.india_risk_flags?.nat2 || versionData[0].parameters.india_risk_flags?.cyp2c19 || versionData[0].parameters.india_risk_flags?.ckd || 'LOW',
              flag_count: [
                versionData[0].parameters.india_risk_flags?.cyp2c19,
                versionData[0].parameters.india_risk_flags?.nat2,
                versionData[0].parameters.india_risk_flags?.ckd,
              ].filter(Boolean).length,
              action_required: (versionData[0].parameters.india_risk_flags?.notes?.length ?? 0) > 0,
            },
          });
        } else if (versionData[0]?.parameters.smiles || drugData.smiles) {
          const { data: admetData } = await admetApi.predict(versionData[0]?.parameters.smiles || drugData.smiles || '');
          setAdmetPrediction(admetData);
        }
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load drug details');
      }
    })();
  }, [selectedDrugId]);

  const selectedPopulationSet = useMemo(() => new Set(selectedPopulationIds), [selectedPopulationIds]);
  const completedRuns = activeBatch?.runs.filter((run) => run.status === 'completed') ?? [];

  const handleCreateDrug = async (data: DrugCreate) => {
    const { data: drug } = await drugApi.createInProject(projectId, data);
    await refreshProject();
    setSelectedDrugId(drug.id);
  };

  const handleCreateVersion = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedDrugId) return;

    setVersionSubmitting(true);
    try {
      await drugVersionApi.create(selectedDrugId, {
        changelog: versionForm.changelog || versionForm.version_note || undefined,
        parameters: {
          molecular_weight: versionForm.molecular_weight,
          logP: versionForm.logP,
          protein_binding_fraction: (versionForm.protein_binding || 0) / 100,
          pKa: versionForm.pKa ?? null,
          cyp_substrates: {
            cyp3a4: versionForm.cyp3a4_substrate ?? false,
            cyp2c19: versionForm.cyp2c19_substrate ?? false,
            cyp3a5: versionForm.cyp3a5_substrate ?? false,
            nat2: versionForm.nat2_substrate ?? false,
            pgp: versionForm.pgp_substrate ?? false,
          },
          admin_routes: versionForm.admin_routes ?? ['oral'],
          oral_bioavailability: versionForm.oral_bioavailability ?? null,
          renal_fraction: versionForm.renal_fraction,
          smiles: versionForm.smiles || '',
          version_note: versionForm.version_note,
        },
      });
      const { data } = await drugVersionApi.list(selectedDrugId);
      setVersions(data);
      setSelectedVersionId(data[0]?.id || '');
      if (selectedDrug) {
        applyDrugToVersionForm(selectedDrug, data[0]);
      }
      if (data[0]?.parameters.admet) {
        setAdmetPrediction({
          ...data[0].parameters.admet,
          india_risk_summary: {
            highest_severity: data[0].parameters.india_risk_flags?.nat2 || data[0].parameters.india_risk_flags?.cyp2c19 || data[0].parameters.india_risk_flags?.ckd || 'LOW',
            flag_count: [data[0].parameters.india_risk_flags?.cyp2c19, data[0].parameters.india_risk_flags?.nat2, data[0].parameters.india_risk_flags?.ckd].filter(Boolean).length,
            action_required: (data[0].parameters.india_risk_flags?.notes?.length ?? 0) > 0,
          },
        });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create drug version');
    } finally {
      setVersionSubmitting(false);
    }
  };

  const handleCreateBatch = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedVersionId) {
      setError('Create a drug version before launching a batch.');
      return;
    }

    const doses = doseInput
      .split(',')
      .map((value) => Number(value.trim()))
      .filter((value) => Number.isFinite(value) && value > 0);
    if (doses.length === 0) {
      setError('Enter at least one valid dose.');
      return;
    }

    const scenarioPopulationIds = selectedPopulationIds.length > 0 ? selectedPopulationIds : [undefined];
    const speciesList = selectedSpecies.length > 0 ? selectedSpecies : ['human_indian'];
    const scenarios = scenarioPopulationIds.flatMap((populationId) =>
      speciesList.flatMap((species) =>
        doses.map((dose) => ({
          population_profile_id: populationId,
          dose_mg: dose,
          admin_route: adminRoute,
          duration_hr: durationHr,
          species,
        })),
      ),
    );

    setBatchSubmitting(true);
    try {
      const { data } = await batchApi.create({
        project_id: projectId,
        drug_version_id: selectedVersionId,
        name: batchName || undefined,
        batch_type: batchType,
        species_list: speciesList,
        scenarios,
      });
      setBatchName('');
      setSelectedRunIds([]);
      setComparison(null);
      await refreshProject(data.id);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create simulation batch');
    } finally {
      setBatchSubmitting(false);
    }
  };

  const handleCompare = async () => {
    if (selectedRunIds.length < 2) {
      setError('Select at least two completed runs to compare.');
      return;
    }
    try {
      const { data } = await comparisonApi.compare(selectedRunIds);
      setComparison(data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to compare selected runs');
    }
  };

  const togglePopulation = (populationId: string) => {
    setSelectedPopulationIds((current) =>
      current.includes(populationId) ? current.filter((id) => id !== populationId) : [...current, populationId],
    );
  };

  const toggleSpecies = (species: string) => {
    setSelectedSpecies((current) =>
      current.includes(species) ? current.filter((item) => item !== species) : [...current, species],
    );
  };

  const toggleRun = (runId: string) => {
    setSelectedRunIds((current) =>
      current.includes(runId) ? current.filter((id) => id !== runId) : [...current, runId],
    );
  };

  const handleTranslateRatRun = async () => {
    const ratRun = completedRuns.find((run) => run.species === 'rat_wistar');
    const populationId = selectedPopulationIds[0] || populations[0]?.id;
    if (!ratRun || !populationId) {
      setError('Need one completed rat run and one Indian population profile for translation.');
      return;
    }
    try {
      const { data } = await translationApi.translateRatToIndian(ratRun.id, populationId);
      setTranslationResult(data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to translate rat run');
    }
  };

  if (loading) {
    return <div className="mx-auto max-w-7xl px-4 py-12"><div className="glass-card h-96 animate-pulse" /></div>;
  }

  if (!project) {
    return <div className="mx-auto max-w-4xl px-4 py-12 text-sm text-rose-400">{error || 'Project not found'}</div>;
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="rounded-[30px] border border-slate-800 bg-[radial-gradient(circle_at_top_left,_rgba(20,184,166,0.12),_transparent_35%),linear-gradient(135deg,_rgba(6,11,19,0.98),_rgba(10,18,31,0.94))] p-8">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div>
            <Link href="/" className="text-xs uppercase tracking-[0.3em] text-slate-500">Back to Projects</Link>
            <h1 className="mt-3 text-4xl font-semibold text-white">{project.name}</h1>
            <p className="mt-3 max-w-3xl text-sm leading-7 text-slate-300">{project.description || 'No description provided yet.'}</p>
          </div>
          <div className="grid min-w-[280px] grid-cols-2 gap-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Drugs</p>
              <p className="mt-2 text-2xl font-semibold text-white">{project.drug_count}</p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Batches</p>
              <p className="mt-2 text-2xl font-semibold text-white">{project.batch_count}</p>
            </div>
          </div>
        </div>
      </div>

      {error && <div className="mt-6 rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}

      <div className="mt-8 grid gap-8 xl:grid-cols-[0.95fr_1.05fr]">
        <div className="space-y-8">
          <section>
            <div className="mb-4">
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Workspace Assets</p>
              <h2 className="mt-2 text-2xl font-semibold text-white">Project Drugs</h2>
            </div>
            <div className="mb-5 grid gap-3">
              {project.drugs.map((drug) => (
                <button
                  key={drug.id}
                  type="button"
                  onClick={() => setSelectedDrugId(drug.id)}
                  className={`rounded-2xl border p-4 text-left transition ${
                    selectedDrugId === drug.id ? 'border-cyan-700/50 bg-cyan-950/20' : 'border-slate-800 bg-slate-950/35 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-white">{drug.name}</p>
                      <p className="mt-1 text-xs text-slate-500">{drug.drug_class || 'Unclassified'}</p>
                    </div>
                    <span className="text-xs text-slate-400">{drug.molecular_weight ?? 'n/a'} g/mol</span>
                  </div>
                </button>
              ))}
            </div>
            <DrugInputForm onSubmit={handleCreateDrug} />
          </section>
        </div>

        <div className="space-y-8">
          <section className="glass-card p-6">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Versioning</p>
                <h2 className="mt-2 text-2xl font-semibold text-white">Drug Version Builder</h2>
              </div>
              <div className="flex items-center gap-3">
                {selectedDrug && <span className="rounded-full border border-cyan-800/40 bg-cyan-950/25 px-3 py-1 text-xs text-cyan-200">{selectedDrug.name}</span>}
                {selectedDrug && <Link href={`/drugs/${selectedDrug.id}/admet`} className="rounded-full border border-slate-800 px-3 py-1 text-xs text-slate-300">Open ADMET Page</Link>}
                <Link href={`/projects/${projectId}/bridging`} className="rounded-full border border-slate-800 px-3 py-1 text-xs text-slate-300">Open Bridging</Link>
              </div>
            </div>

            {!selectedDrug ? (
              <p className="mt-6 text-sm text-slate-400">Select a project drug to create immutable parameter snapshots.</p>
            ) : (
              <div className="mt-6 space-y-6">
                <div className="grid gap-3 md:grid-cols-2">
                  {versions.map((version) => (
                    <button
                      key={version.id}
                      type="button"
                      onClick={() => {
                        setSelectedVersionId(version.id);
                        if (selectedDrug) applyDrugToVersionForm(selectedDrug, version);
                      }}
                      className={`rounded-2xl border p-4 text-left ${
                        selectedVersionId === version.id ? 'border-emerald-700/50 bg-emerald-950/20' : 'border-slate-800 bg-slate-950/35'
                      }`}
                    >
                      <p className="text-sm font-semibold text-white">Version {version.version_number}</p>
                      <p className="mt-1 text-xs text-slate-500">{version.parameters.version_note || version.changelog || 'Snapshot of current parameters'}</p>
                    </button>
                  ))}
                </div>

                <form onSubmit={handleCreateVersion} className="grid gap-4">
                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <label className="label-text">SMILES</label>
                      <input className="input-field" value={versionForm.smiles || ''} onChange={(e) => setVersionForm((current) => ({ ...current, smiles: e.target.value }))} />
                    </div>
                    <div>
                      <label className="label-text">Oral Bioavailability (0-1)</label>
                      <input type="number" step="0.01" className="input-field" value={versionForm.oral_bioavailability ?? ''} onChange={(e) => setVersionForm((current) => ({ ...current, oral_bioavailability: e.target.value ? Number(e.target.value) : undefined }))} />
                    </div>
                    <div>
                      <label className="label-text">Molecular Weight</label>
                      <input type="number" className="input-field" value={versionForm.molecular_weight} onChange={(e) => setVersionForm((current) => ({ ...current, molecular_weight: Number(e.target.value) }))} />
                    </div>
                    <div>
                      <label className="label-text">LogP</label>
                      <input type="number" className="input-field" value={versionForm.logP} onChange={(e) => setVersionForm((current) => ({ ...current, logP: Number(e.target.value) }))} />
                    </div>
                    <div>
                      <label className="label-text">Protein Binding (%)</label>
                      <input type="number" className="input-field" value={versionForm.protein_binding} onChange={(e) => setVersionForm((current) => ({ ...current, protein_binding: Number(e.target.value) }))} />
                    </div>
                    <div>
                      <label className="label-text">pKa</label>
                      <input type="number" className="input-field" value={versionForm.pKa ?? ''} onChange={(e) => setVersionForm((current) => ({ ...current, pKa: e.target.value ? Number(e.target.value) : undefined }))} />
                    </div>
                    <div>
                      <label className="label-text">Renal Fraction (0-1)</label>
                      <input type="number" step="0.01" className="input-field" value={versionForm.renal_fraction} onChange={(e) => setVersionForm((current) => ({ ...current, renal_fraction: Number(e.target.value) }))} />
                    </div>
                  </div>

                  <div className="grid gap-3 md:grid-cols-3">
                    {[
                      ['cyp3a4_substrate', 'CYP3A4'],
                      ['cyp2c19_substrate', 'CYP2C19'],
                      ['cyp3a5_substrate', 'CYP3A5'],
                      ['nat2_substrate', 'NAT2'],
                      ['pgp_substrate', 'P-gp'],
                    ].map(([key, label]) => (
                      <label key={key} className="flex items-center gap-3 rounded-2xl border border-slate-800 bg-slate-950/35 px-4 py-3 text-sm text-slate-300">
                        <input type="checkbox" checked={Boolean(versionForm[key as keyof VersionFormState])} onChange={(e) => setVersionForm((current) => ({ ...current, [key]: e.target.checked }))} />
                        {label}
                      </label>
                    ))}
                  </div>

                  <div>
                    <label className="label-text">Version Note</label>
                    <textarea className="input-field min-h-[110px] resize-none" value={versionForm.version_note} onChange={(e) => setVersionForm((current) => ({ ...current, version_note: e.target.value }))} placeholder="Added NAT2 flag based on literature" />
                  </div>

                  <div>
                    <label className="label-text">Changelog</label>
                    <textarea className="input-field min-h-[90px] resize-none" value={versionForm.changelog} onChange={(e) => setVersionForm((current) => ({ ...current, changelog: e.target.value }))} placeholder="Optional release note shown in version history" />
                  </div>

                  <button className="btn-primary" disabled={versionSubmitting}>
                    {versionSubmitting ? 'Saving version...' : 'Create Immutable Version'}
                  </button>
                </form>

                {admetPrediction && <ADMETPanel admet={admetPrediction} />}
              </div>
            )}
          </section>

          <section className="glass-card p-6">
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Simulation Workflow</p>
              <h2 className="mt-2 text-2xl font-semibold text-white">Batch Designer</h2>
            </div>

            <form onSubmit={handleCreateBatch} className="mt-6 grid gap-5">
              <div>
                <label className="label-text">Batch Name</label>
                <input className="input-field" value={batchName} onChange={(e) => setBatchName(e.target.value)} placeholder="e.g. Isoniazid species bridge" />
              </div>
              <div>
                <label className="label-text">Drug Version</label>
                <select className="input-field" value={selectedVersionId} onChange={(e) => setSelectedVersionId(e.target.value)}>
                  <option value="">Select version</option>
                  {versions.map((version) => (
                    <option key={version.id} value={version.id}>
                      Version {version.version_number} {version.changelog ? `- ${version.changelog}` : ''}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid gap-4 md:grid-cols-4">
                <div>
                  <label className="label-text">Batch Type</label>
                  <select className="input-field" value={batchType} onChange={(e) => setBatchType(e.target.value)}>
                    {['dose_escalation', 'species_comparison', 'population_comparison'].map((option) => <option key={option} value={option}>{option}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label-text">Doses (comma separated)</label>
                  <input className="input-field" value={doseInput} onChange={(e) => setDoseInput(e.target.value)} />
                </div>
                <div>
                  <label className="label-text">Route</label>
                  <select className="input-field" value={adminRoute} onChange={(e) => setAdminRoute(e.target.value)}>
                    {['oral', 'iv', 'im', 'transdermal'].map((route) => <option key={route} value={route}>{route}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label-text">Duration (hr)</label>
                  <input type="number" className="input-field" value={durationHr} onChange={(e) => setDurationHr(Number(e.target.value))} />
                </div>
              </div>

              <div>
                <label className="label-text">Population Profiles</label>
                <div className="grid max-h-60 gap-3 overflow-y-auto rounded-3xl border border-slate-800 bg-slate-950/30 p-4 md:grid-cols-2">
                  {populations.map((population) => (
                    <label key={population.id} className="flex items-center gap-3 rounded-2xl border border-slate-800 px-3 py-3 text-sm text-slate-300">
                      <input type="checkbox" checked={selectedPopulationSet.has(population.id)} onChange={() => togglePopulation(population.id)} />
                      <span>
                        {population.profile_name.replace(/_/g, ' ')}
                        <span className="block text-xs text-slate-500">{population.state}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <label className="label-text">Species Overlay</label>
                <div className="grid gap-3 rounded-3xl border border-slate-800 bg-slate-950/30 p-4 md:grid-cols-2">
                  {speciesOptions.map((option) => (
                    <label key={option} className="flex items-center gap-3 rounded-2xl border border-slate-800 px-3 py-3 text-sm text-slate-300">
                      <input type="checkbox" checked={selectedSpecies.includes(option)} onChange={() => toggleSpecies(option)} />
                      <span>{option}</span>
                    </label>
                  ))}
                </div>
              </div>

              <button className="btn-primary" disabled={batchSubmitting}>
                {batchSubmitting ? 'Launching batch...' : 'Create Simulation Batch'}
              </button>
            </form>
          </section>
        </div>
      </div>

      <section className="mt-10 grid gap-8 xl:grid-cols-[1.1fr_0.9fr]">
        <div className="glass-card p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Batch History</p>
              <h2 className="mt-2 text-2xl font-semibold text-white">Simulation Runs</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              {project.batches.map((batch) => (
                <button
                  key={batch.id}
                  type="button"
                  onClick={async () => {
                    const { data } = await batchApi.get(batch.id);
                    setActiveBatch(data);
                    setSelectedRunIds([]);
                    setComparison(null);
                  }}
                  className={`rounded-full border px-4 py-2 text-xs uppercase tracking-[0.2em] ${
                    activeBatch?.id === batch.id ? 'border-cyan-700/50 bg-cyan-950/20 text-cyan-200' : 'border-slate-800 bg-slate-950/35 text-slate-400'
                  }`}
                >
                  {batch.name || batch.id.slice(0, 8)}
                </button>
              ))}
            </div>
          </div>

          {!activeBatch ? (
            <p className="mt-6 text-sm text-slate-400">No simulation batches yet.</p>
          ) : (
            <div className="mt-6 space-y-4">
              <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-sm font-semibold text-white">{activeBatch.name || 'Untitled batch'}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {activeBatch.completed_count}/{activeBatch.run_count} completed - {activeBatch.status} - {activeBatch.batch_type}
                </p>
                <p className="mt-2 text-xs text-slate-400">{activeBatch.species_list.join(', ')}</p>
              </div>

              <div className="space-y-3">
                {activeBatch.runs.map((run) => (
                  <label
                    key={run.id}
                    className={`flex items-center gap-4 rounded-2xl border px-4 py-4 ${
                      run.status === 'completed' ? 'border-emerald-900/40 bg-emerald-950/10' : 'border-slate-800 bg-slate-950/30'
                    }`}
                  >
                    <input type="checkbox" disabled={run.status !== 'completed'} checked={selectedRunIds.includes(run.id)} onChange={() => toggleRun(run.id)} />
                    <div className="flex-1">
                      <div className="flex flex-wrap items-center gap-3">
                        <p className="text-sm font-semibold text-white">Run {run.id.slice(0, 8)}</p>
                        <span className="text-xs text-slate-500">{run.dose_mg} mg</span>
                        <span className="text-xs text-slate-500">{run.species}</span>
                        <span className="rounded-full border border-slate-800 px-2 py-1 text-[10px] uppercase tracking-[0.2em] text-slate-400">{run.status}</span>
                      </div>
                      <div className="mt-2 grid gap-2 text-xs text-slate-500 md:grid-cols-4">
                        <span>Cmax: {run.cmax?.toFixed(2) ?? 'n/a'}</span>
                        <span>Tmax: {run.tmax?.toFixed(2) ?? 'n/a'}</span>
                        <span>AUC: {run.auc?.toFixed(2) ?? 'n/a'}</span>
                        <span>T1/2: {run.t_half?.toFixed(2) ?? 'n/a'}</span>
                      </div>
                    </div>
                  </label>
                ))}
              </div>

              <button className="btn-primary" disabled={selectedRunIds.length < 2} onClick={handleCompare}>
                Compare Selected Runs
              </button>
              <button className="rounded-full border border-cyan-700/40 bg-cyan-950/20 px-4 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-cyan-200" onClick={handleTranslateRatRun} type="button">
                Translate Rat Run
              </button>
            </div>
          )}
        </div>

        <div className="space-y-8">
          <InsightPanel summary={comparison?.insight_summary} insights={comparison?.insights ?? []} />
          {translationResult && <SpeciesTranslationPanel translation={translationResult} />}
          {comparison && <ComparisonChart comparison={comparison} />}
          {completedRuns.length > 0 && !comparison && (
            <div className="glass-card p-6 text-sm text-slate-400">
              Select at least two completed runs from the active batch to overlay curves and generate decision-support insights.
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
