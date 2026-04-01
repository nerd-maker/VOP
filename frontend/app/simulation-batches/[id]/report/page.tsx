'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useMemo, useState } from 'react';

import AuditTrailPanel from '@/components/AuditTrailPanel';
import PopulationRiskPanel from '@/components/PopulationRiskPanel';
import RegCheckPushButton from '@/components/RegCheckPushButton';
import ReportDownloadButton from '@/components/ReportDownloadButton';
import SubgroupTable from '@/components/SubgroupTable';
import { batchApi, projectApi, reportApi, simulationApi } from '@/lib/api';
import type { AuditLogEntry, PopulationPKResult, ProjectDetail, SimulationBatch } from '@/lib/types';

function highestSeverity(result: PopulationPKResult) {
  if (result.indian_risk_flags.some((flag) => flag.severity === 'CRITICAL')) return 'CRITICAL';
  if (result.indian_risk_flags.some((flag) => flag.severity === 'HIGH')) return 'HIGH';
  return 'LOW';
}

function ichE5Statement(result: PopulationPKResult) {
  const severity = highestSeverity(result);
  if (severity === 'CRITICAL' || result.indian_risk_flags.length >= 2) {
    return 'ICH E5 Ethnic Sensitivity: Significant ethnic sensitivity detected. Local Indian PK study recommended before CDSCO approval.';
  }
  if (severity === 'HIGH') {
    return 'ICH E5 Ethnic Sensitivity: Moderate ethnic sensitivity detected. Population PK sub-study in Indian patients is recommended.';
  }
  return 'ICH E5 Ethnic Sensitivity: Minimal ethnic sensitivity detected. Bridging without local PK study may be acceptable.';
}

export default function ReportPreviewPage() {
  const params = useParams();
  const batchId = params.id as string;

  const [batch, setBatch] = useState<SimulationBatch | null>(null);
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [result, setResult] = useState<PopulationPKResult | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const batchResponse = await batchApi.get(batchId);
        setBatch(batchResponse.data);
        const [resultResponse, projectResponse, auditResponse] = await Promise.all([
          simulationApi.getMonteCarloResult(batchId),
          projectApi.get(batchResponse.data.project_id),
          reportApi.getAuditTrail(batchId),
        ]);
        setResult(resultResponse.data.result);
        setProject(projectResponse.data);
        setAuditLogs(auditResponse.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load report preview');
      }
    };

    load();
  }, [batchId]);

  const pkRows = useMemo(() => {
    if (!result) return [];
    const cmaxCv = result.Cmax_mean ? (result.Cmax_sd / result.Cmax_mean) * 100 : 0;
    const aucCv = result.AUC_mean ? (result.AUC_sd / result.AUC_mean) * 100 : 0;
    return [
      ['Cmax', result.Cmax_median, result.Cmax_p5, result.Cmax_p95, cmaxCv],
      ['AUC', result.AUC_median, result.AUC_p5, result.AUC_p95, aucCv],
      ['T_half', result.T_half_median, result.T_half_p5, result.T_half_p95, null],
    ];
  }, [result]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-12">
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link href={`/simulation-batches/${batchId}/population`} className="text-xs uppercase tracking-[0.25em] text-slate-500">
            Back to population results
          </Link>
          <h1 className="mt-3 text-4xl font-semibold text-white">CDSCO Report Preview</h1>
          <p className="mt-3 text-sm text-slate-400">
            {result?.drug_name || 'Drug pending'} | {project?.name || 'Project pending'} | {new Date().toLocaleDateString()} | {result?.n_patients ?? 0} patients
          </p>
        </div>
        <div className="space-y-3">
          <ReportDownloadButton batchId={batchId} disabled={batch?.status !== 'completed'} sponsorName={project?.name} />
          <RegCheckPushButton batchId={batchId} />
        </div>
      </div>

      {error && <div className="rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}

      {result && (
        <div className="space-y-8">
          <div className="glass-card p-6">
            <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Executive Summary</p>
            <div className="mt-4 grid gap-4 md:grid-cols-4">
              <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Cmax Median</p>
                <p className="mt-2 text-3xl font-semibold text-white">{result.Cmax_median.toFixed(2)}</p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-slate-500">AUC Median</p>
                <p className="mt-2 text-3xl font-semibold text-white">{result.AUC_median.toFixed(2)}</p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-slate-500">T_half Median</p>
                <p className="mt-2 text-3xl font-semibold text-white">{result.T_half_median.toFixed(2)}</p>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Highest Risk</p>
                <p className={`mt-2 inline-flex rounded-full px-3 py-1 text-sm font-semibold ${
                  highestSeverity(result) === 'CRITICAL' ? 'bg-rose-500/20 text-rose-200' :
                  highestSeverity(result) === 'HIGH' ? 'bg-amber-500/20 text-amber-200' :
                  'bg-emerald-500/20 text-emerald-200'
                }`}>
                  {highestSeverity(result)}
                </p>
              </div>
            </div>
          </div>

          <PopulationRiskPanel result={result} />

          <div className="glass-card overflow-hidden">
            <div className="border-b border-slate-800 px-6 py-4">
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">PK Summary</p>
              <h3 className="mt-2 text-xl font-semibold text-white">Population PK Table</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-950/40 text-xs uppercase tracking-[0.2em] text-slate-500">
                  <tr>
                    <th className="px-6 py-3">Parameter</th>
                    <th className="px-6 py-3">Median</th>
                    <th className="px-6 py-3">P5</th>
                    <th className="px-6 py-3">P95</th>
                    <th className="px-6 py-3">CV%</th>
                  </tr>
                </thead>
                <tbody>
                  {pkRows.map(([name, median, p5, p95, cv]) => (
                    <tr key={name as string} className="border-t border-slate-800/70">
                      <td className="px-6 py-4 font-medium text-white">{name}</td>
                      <td className="px-6 py-4">{(median as number).toFixed(2)}</td>
                      <td className="px-6 py-4">{(p5 as number).toFixed(2)}</td>
                      <td className="px-6 py-4">{(p95 as number).toFixed(2)}</td>
                      <td className="px-6 py-4">{cv === null ? '—' : `${(cv as number).toFixed(1)}%`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <SubgroupTable result={result} />

          <div className="rounded-3xl border border-emerald-700/30 bg-emerald-950/20 p-6">
            <p className="text-xs uppercase tracking-[0.25em] text-emerald-300">Dose Recommendation</p>
            <p className="mt-3 text-sm text-emerald-100">{result.dose_recommendation}</p>
            <div className="mt-4 overflow-x-auto">
              <table className="min-w-full text-left text-sm text-emerald-100">
                <thead className="text-xs uppercase tracking-[0.2em] text-emerald-300">
                  <tr>
                    <th className="py-2 pr-4">Subgroup</th>
                    <th className="py-2 pr-4">Recommendation</th>
                    <th className="py-2">Rationale</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ['CKD (GFR 30-60 mL/min)', 'Reduce dose 30-50%', 'Indian CKD prevalence 17%; lower GFR increases exposure'],
                    ['Geriatric (>65 yr)', 'Start at 50% dose, titrate', 'Age-related decline increases exposure variability'],
                    ['CYP2C19 PM', 'Reduce dose 50% or genotype guide', 'Higher exposure in poor metabolizers'],
                    ['NAT2 slow', 'Phenotype-guided dosing where relevant', 'Accumulation and hepatotoxicity risk'],
                  ].map((row) => (
                    <tr key={row[0]} className="border-t border-emerald-900/40">
                      <td className="py-3 pr-4">{row[0]}</td>
                      <td className="py-3 pr-4">{row[1]}</td>
                      <td className="py-3">{row[2]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="glass-card p-6">
            <p className="text-xs uppercase tracking-[0.25em] text-slate-500">ICH E5 Statement</p>
            <div className="mt-4 rounded-2xl border border-slate-800 bg-slate-950/35 p-4 text-sm text-slate-200">
              {ichE5Statement(result)}
            </div>
          </div>

          <AuditTrailPanel batchId={batchId} logs={auditLogs} />

          <div className="text-xs uppercase tracking-[0.2em] text-slate-500">
            Platform {result.platform_version || 'VirtualPharma-India v0.5'} | Model {result.model_version || 'pbpk_14compartment_v0.2'} | Simulation {batchId} | Seed {result.seed ?? 'n/a'}
          </div>
        </div>
      )}
    </div>
  );
}
