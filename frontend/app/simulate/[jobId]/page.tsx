'use client';

import { useState } from 'react';
import { useParams } from 'next/navigation';
import SimulationStatus from '@/components/SimulationStatus';
import ResultsViewer from '@/components/ResultsViewer';
import type { Simulation } from '@/lib/types';

export default function SimulationResultPage() {
  const params = useParams();
  const jobId = params.jobId as string;
  const [completed, setCompleted] = useState<Simulation | null>(null);

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <h1 className="text-3xl font-bold text-white mb-2">🧬 Simulation Results</h1>
      <p className="text-slate-500 text-sm mb-8 font-mono">Job: {jobId}</p>

      <SimulationStatus
        jobId={jobId}
        onComplete={(sim) => setCompleted(sim)}
      />

      {completed?.result_data && (
        <div className="mt-8">
          <ResultsViewer result={completed.result_data} />
        </div>
      )}
    </div>
  );
}
