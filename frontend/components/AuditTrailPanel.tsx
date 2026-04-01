'use client';

import { useState } from 'react';

import { reportApi } from '@/lib/api';
import type { AuditLogEntry, IntegrityVerificationResponse } from '@/lib/types';

interface AuditTrailPanelProps {
  batchId: string;
  logs: AuditLogEntry[];
}

export default function AuditTrailPanel({ batchId, logs }: AuditTrailPanelProps) {
  const [expanded, setExpanded] = useState(false);
  const [verification, setVerification] = useState<IntegrityVerificationResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const handleVerify = async () => {
    setLoading(true);
    try {
      const response = await reportApi.verifyIntegrity(batchId);
      setVerification(response.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="glass-card p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Audit Trail</p>
          <h3 className="mt-2 text-xl font-semibold text-white">GxP Traceability</h3>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handleVerify}
            disabled={loading}
            className="rounded-full border border-emerald-700/70 px-4 py-2 text-xs uppercase tracking-[0.2em] text-emerald-100 disabled:opacity-50"
          >
            {loading ? 'Verifying...' : 'Verify Integrity'}
          </button>
          <button
            type="button"
            onClick={() => setExpanded((value) => !value)}
            className="rounded-full border border-slate-800 px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-300"
          >
            {expanded ? 'Hide Audit Trail' : 'Show Audit Trail'}
          </button>
        </div>
      </div>

      {verification && (
        <div className={`mt-4 rounded-2xl border p-4 text-sm ${verification.verified ? 'border-emerald-700/50 bg-emerald-950/20 text-emerald-200' : 'border-rose-700/50 bg-rose-950/20 text-rose-200'}`}>
          {verification.verified ? 'Integrity verified. Result checksum matches the stored simulation snapshot.' : verification.reason || 'Integrity verification failed.'}
        </div>
      )}

      {expanded && (
        <div className="mt-6 space-y-3">
          {logs.length === 0 ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4 text-sm text-slate-400">
              No audit events recorded for this batch yet.
            </div>
          ) : (
            logs.map((log) => (
              <div key={log.id} className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-white">{log.action}</p>
                    <p className="mt-1 text-xs uppercase tracking-[0.2em] text-slate-500">
                      {log.model_version || 'model n/a'}
                    </p>
                  </div>
                  <p className="text-xs text-slate-400">{log.timestamp ? new Date(log.timestamp).toLocaleString() : 'Timestamp unavailable'}</p>
                </div>
                {log.notes && <p className="mt-3 text-sm text-slate-300">{log.notes}</p>}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
