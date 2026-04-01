'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useMemo, useState } from 'react';

import { projectApi } from '@/lib/api';
import type { ProjectDetail } from '@/lib/types';

export default function ProjectReportsPage() {
  const params = useParams();
  const projectId = params.id as string;

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const response = await projectApi.get(projectId);
        setProject(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load project reports');
      }
    };
    load();
  }, [projectId]);

  const completedBatches = useMemo(
    () =>
      (project?.batches || []).filter((batch) =>
        batch.status === 'completed' && (query ? (batch.name || '').toLowerCase().includes(query.toLowerCase()) : true),
      ),
    [project, query],
  );

  return (
    <div className="mx-auto max-w-6xl px-4 py-12">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <Link href={`/projects/${projectId}`} className="text-xs uppercase tracking-[0.25em] text-slate-500">
            Back to workspace
          </Link>
          <h1 className="mt-3 text-4xl font-semibold text-white">Report History</h1>
          <p className="mt-3 text-sm text-slate-400">{project?.name || 'Project'} regulatory outputs and download history.</p>
        </div>
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Filter by batch name"
          className="w-full max-w-sm rounded-2xl border border-slate-800 bg-slate-950/35 px-4 py-3 text-sm text-slate-100 outline-none"
        />
      </div>

      {error && <div className="rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}

      <div className="glass-card overflow-hidden">
        <div className="border-b border-slate-800 px-6 py-4">
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Completed Batches</p>
          <h3 className="mt-2 text-xl font-semibold text-white">CDSCO Reportable Simulations</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm text-slate-300">
            <thead className="bg-slate-950/40 text-xs uppercase tracking-[0.2em] text-slate-500">
              <tr>
                <th className="px-6 py-3">Batch</th>
                <th className="px-6 py-3">Type</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3">Created</th>
                <th className="px-6 py-3">Open</th>
              </tr>
            </thead>
            <tbody>
              {completedBatches.map((batch) => (
                <tr key={batch.id} className="border-t border-slate-800/70">
                  <td className="px-6 py-4 font-medium text-white">{batch.name || batch.id.slice(0, 8)}</td>
                  <td className="px-6 py-4">{batch.batch_type}</td>
                  <td className="px-6 py-4">{batch.status}</td>
                  <td className="px-6 py-4">{new Date(batch.created_at).toLocaleDateString()}</td>
                  <td className="px-6 py-4">
                    <Link href={`/simulation-batches/${batch.id}/report`} className="text-cyan-300 hover:text-cyan-200">
                      Open report
                    </Link>
                  </td>
                </tr>
              ))}
              {completedBatches.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-slate-400">
                    No completed reportable batches found for this project.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
