'use client';

import { useEffect, useState, useCallback } from 'react';
import { simulationApi } from '@/lib/api';
import type { Simulation } from '@/lib/types';

interface SimulationStatusProps {
  jobId: string;
  onComplete?: (sim: Simulation) => void;
}

export default function SimulationStatus({ jobId, onComplete }: SimulationStatusProps) {
  const [sim, setSim] = useState<Simulation | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState('');

  const pollStatus = useCallback(async () => {
    try {
      const { data } = await simulationApi.get(jobId);
      setSim(data);
      if (data.status === 'complete' && onComplete) {
        onComplete(data);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to fetch status');
    }
  }, [jobId, onComplete]);

  // Poll every 2 seconds while queued or running
  useEffect(() => {
    pollStatus();
    const interval = setInterval(() => {
      if (sim?.status === 'complete' || sim?.status === 'failed' || sim?.status === 'cancelled') return;
      pollStatus();
    }, 2000);
    return () => clearInterval(interval);
  }, [pollStatus, sim?.status]);

  // Elapsed timer
  useEffect(() => {
    if (sim?.status === 'queued' || sim?.status === 'running') {
      const timer = setInterval(() => setElapsed((e) => e + 1), 1000);
      return () => clearInterval(timer);
    }
  }, [sim?.status]);

  const handleRetry = () => {
    setError('');
    setSim(null);
    setElapsed(0);
    pollStatus();
  };

  const handleCancel = async () => {
    try {
      await simulationApi.cancel(jobId);
      pollStatus();
    } catch (err: any) {
      setError(err.message || 'Failed to cancel');
    }
  };

  const statusConfig: Record<string, { icon: string; color: string; bg: string; label: string }> = {
    queued:    { icon: '⏳', color: 'text-blue-400',    bg: 'bg-blue-900/20 border-blue-800/40',    label: 'Queued for processing...' },
    running:   { icon: '🔄', color: 'text-teal-400',    bg: 'bg-teal-900/20 border-teal-800/40',   label: 'Running simulation...' },
    complete:  { icon: '✅', color: 'text-emerald-400', bg: 'bg-emerald-900/20 border-emerald-800/40', label: 'Simulation complete!' },
    failed:    { icon: '❌', color: 'text-rose-400',    bg: 'bg-rose-900/20 border-rose-800/40',    label: 'Simulation failed' },
    cancelled: { icon: '⚫', color: 'text-slate-400',   bg: 'bg-slate-900/20 border-slate-700/40',  label: 'Simulation cancelled' },
  };

  if (error) {
    return (
      <div className="glass-card p-6 border border-rose-800/40">
        <p className="text-rose-400">❌ Error: {error}</p>
        <button onClick={handleRetry} className="btn-secondary mt-3 text-sm">Retry</button>
      </div>
    );
  }

  if (!sim) {
    return (
      <div className="glass-card p-6 animate-pulse">
        <div className="h-6 bg-slate-800 rounded w-48" />
      </div>
    );
  }

  const config = statusConfig[sim.status] || statusConfig.queued;

  return (
    <div className={`glass-card p-6 border ${config.bg} transition-all`}>
      <div className="flex items-center gap-4">
        <span className="text-3xl">
          {(sim.status === 'running' || sim.status === 'queued') ? (
            <span className="inline-block animate-spin">{config.icon}</span>
          ) : config.icon}
        </span>
        <div className="flex-1">
          <div className={`text-lg font-bold ${config.color}`}>{config.label}</div>
          <div className="text-sm text-slate-500">
            Job ID: <span className="font-mono text-xs">{jobId}</span>
          </div>
          {sim.celery_task_id && (
            <div className="text-xs text-slate-600 mt-0.5">
              Celery: <span className="font-mono">{sim.celery_task_id}</span>
            </div>
          )}
        </div>
        {(sim.status === 'queued' || sim.status === 'running') && (
          <div className="text-right">
            <div className="text-2xl font-mono text-slate-300">{elapsed}s</div>
            <button onClick={handleCancel} className="text-xs text-rose-400 hover:text-rose-300 mt-1 transition-colors">
              Cancel
            </button>
          </div>
        )}
      </div>

      {/* Progress bar for running */}
      {sim.status === 'running' && (
        <div className="mt-4 h-1.5 bg-slate-800 rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-teal-500 to-blue-500 rounded-full animate-pulse"
               style={{ width: `${Math.min(elapsed * 3, 90)}%`, transition: 'width 1s ease' }} />
        </div>
      )}

      {/* Error message for failed */}
      {sim.status === 'failed' && sim.error_message && (
        <div className="mt-4 p-3 bg-rose-950/30 rounded-lg text-sm text-rose-300 font-mono">
          {sim.error_message}
        </div>
      )}

      {/* Model watermark */}
      {sim.model_version && (
        <div className="mt-3 text-xs text-slate-600">
          Model: {sim.model_version}
        </div>
      )}
    </div>
  );
}
