'use client';

import { useState } from 'react';

import { reportApi } from '@/lib/api';

interface RegCheckPushButtonProps {
  batchId: string;
}

export default function RegCheckPushButton({ batchId }: RegCheckPushButtonProps) {
  const enabled = process.env.NEXT_PUBLIC_REGCHECK_ENABLED === 'true';
  const [message, setMessage] = useState('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');

  if (!enabled) {
    return null;
  }

  const handlePush = async () => {
    setStatus('loading');
    setMessage('');
    try {
      const response = await reportApi.pushToRegCheck(batchId);
      const recordId = response.data.record_id || response.data.local_id || 'queued';
      setStatus(response.data.status === 'push_failed' ? 'error' : 'success');
      setMessage(
        response.data.status === 'push_failed'
          ? response.data.error || 'RegCheck push failed'
          : `RegCheck sync completed. Record: ${recordId}`,
      );
    } catch (err: any) {
      setStatus('error');
      setMessage(err.response?.data?.detail || 'Failed to push to RegCheck-India');
    }
  };

  return (
    <div className="space-y-2">
      <button
        type="button"
        onClick={handlePush}
        disabled={status === 'loading'}
        className="rounded-full border border-cyan-700/70 bg-cyan-950/40 px-4 py-2 text-xs uppercase tracking-[0.2em] text-cyan-100 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {status === 'loading' ? 'Pushing...' : 'Push to RegCheck-India'}
      </button>
      {message && (
        <p className={`text-sm ${status === 'error' ? 'text-rose-300' : 'text-emerald-300'}`}>
          {message}
        </p>
      )}
    </div>
  );
}
