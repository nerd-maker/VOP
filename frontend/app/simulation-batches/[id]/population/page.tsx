'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

import PopulationPKChart from '@/components/PopulationPKChart';
import PopulationRiskPanel from '@/components/PopulationRiskPanel';
import StatsSummaryCard from '@/components/StatsSummaryCard';
import SubgroupTable from '@/components/SubgroupTable';
import { simulationApi } from '@/lib/api';
import type { PopulationPKResult } from '@/lib/types';

export default function PopulationResultsPage() {
  const params = useParams();
  const batchId = params.id as string;

  const [result, setResult] = useState<PopulationPKResult | null>(null);
  const [status, setStatus] = useState('pending');
  const [error, setError] = useState('');

  useEffect(() => {
    let timer: NodeJS.Timeout | undefined;

    const poll = async () => {
      try {
        const response = await simulationApi.getMonteCarloResult(batchId);
        setResult(response.data.result);
        setStatus(response.data.status);
      } catch (err: any) {
        if (err.response?.status === 425) {
          setStatus('running');
          timer = setTimeout(poll, 3000);
          return;
        }
        setError(err.response?.data?.detail || 'Failed to load Monte Carlo result');
      }
    };

    poll();
    return () => {
      if (timer) clearTimeout(timer);
    };
  }, [batchId]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-12">
      <div className="mb-8 flex items-start justify-between gap-4">
        <div>
          <Link href="/simulate/monte-carlo" className="text-xs uppercase tracking-[0.25em] text-slate-500">Back to Monte Carlo</Link>
          <h1 className="mt-3 text-4xl font-semibold text-white">Population PK Results</h1>
          <p className="mt-3 text-sm text-slate-400">Batch {batchId.slice(0, 8)} status: {status}</p>
        </div>
        <div className="flex gap-3">
          <Link href={`/simulation-batches/${batchId}/report`} className="rounded-full border border-cyan-800/70 px-4 py-2 text-xs uppercase tracking-[0.2em] text-cyan-200">
            Open Regulatory Report
          </Link>
          <button type="button" onClick={() => window.print()} className="rounded-full border border-slate-800 px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
            Export Report
          </button>
        </div>
      </div>

      {error && <div className="rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {!result && !error && <div className="glass-card p-6 text-sm text-slate-400">Monte Carlo simulation is still running. Polling for completion...</div>}

      {result && (
        <div className="space-y-8">
          <StatsSummaryCard result={result} />
          <PopulationRiskPanel result={result} />
          <PopulationPKChart result={result} />
          <SubgroupTable result={result} />
        </div>
      )}
    </div>
  );
}
