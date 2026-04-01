'use client';

import { useState } from 'react';

import { reportApi } from '@/lib/api';

interface ReportDownloadButtonProps {
  batchId: string;
  disabled?: boolean;
  sponsorName?: string;
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export default function ReportDownloadButton({ batchId, disabled = false, sponsorName }: ReportDownloadButtonProps) {
  const [loading, setLoading] = useState<'docx' | 'pdf' | null>(null);
  const [error, setError] = useState('');

  const handleDownload = async (format: 'docx' | 'pdf') => {
    setError('');
    setLoading(format);
    try {
      const response = format === 'docx'
        ? await reportApi.downloadDocx(batchId, sponsorName)
        : await reportApi.downloadPdf(batchId, sponsorName);
      triggerDownload(response.data, `cdsco-report-${batchId}.${format}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || `Failed to download ${format.toUpperCase()} report`);
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          disabled={disabled || loading !== null}
          onClick={() => handleDownload('docx')}
          className="rounded-full border border-slate-700 px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading === 'docx' ? 'Downloading...' : 'Download Word (.docx)'}
        </button>
        <button
          type="button"
          disabled={disabled || loading !== null}
          onClick={() => handleDownload('pdf')}
          className="rounded-full border border-slate-700 px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading === 'pdf' ? 'Downloading...' : 'Download PDF'}
        </button>
      </div>
      {error && <p className="text-sm text-rose-300">{error}</p>}
    </div>
  );
}
