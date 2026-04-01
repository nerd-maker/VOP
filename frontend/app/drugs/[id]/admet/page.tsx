'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

import ADMETPanel from '@/components/ADMETPanel';
import { admetApi, drugApi, drugVersionApi } from '@/lib/api';
import type { ADMETPredictionResponse, Drug, DrugVersion } from '@/lib/types';

export default function DrugAdmetPage() {
  const params = useParams();
  const drugId = params.id as string;

  const [drug, setDrug] = useState<Drug | null>(null);
  const [latestVersion, setLatestVersion] = useState<DrugVersion | null>(null);
  const [admet, setAdmet] = useState<ADMETPredictionResponse | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const [{ data: drugData }, { data: versions }] = await Promise.all([
          drugApi.get(drugId),
          drugVersionApi.list(drugId),
        ]);
        setDrug(drugData);
        setLatestVersion(versions[0] ?? null);

        const smiles = versions[0]?.parameters.smiles || drugData.smiles;
        if (!smiles) {
          setError('No SMILES string available for this drug.');
          return;
        }

        if (versions[0]?.parameters.admet) {
          setAdmet({
            ...versions[0].parameters.admet,
            india_risk_summary: {
              highest_severity: versions[0].parameters.india_risk_flags?.nat2 || versions[0].parameters.india_risk_flags?.cyp2c19 || versions[0].parameters.india_risk_flags?.ckd || 'LOW',
              flag_count: [
                versions[0].parameters.india_risk_flags?.cyp2c19,
                versions[0].parameters.india_risk_flags?.nat2,
                versions[0].parameters.india_risk_flags?.ckd,
              ].filter(Boolean).length,
              action_required: (versions[0].parameters.india_risk_flags?.notes?.length ?? 0) > 0,
            },
          });
          return;
        }

        const { data } = await admetApi.predict(smiles, versions[0]?.id);
        setAdmet(data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load ADMET prediction');
      }
    })();
  }, [drugId]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-12">
      <div className="mb-8 flex items-center justify-between gap-4">
        <div>
          <Link href={`/drugs/${drugId}`} className="text-xs uppercase tracking-[0.25em] text-slate-500">Back to Drug</Link>
          <h1 className="mt-3 text-4xl font-semibold text-white">{drug?.name || 'Drug ADMET'}</h1>
          <p className="mt-3 text-sm text-slate-400">
            {latestVersion ? `Version ${latestVersion.version_number} ADMET screen for India-specific risk.` : 'No version snapshot available.'}
          </p>
        </div>
      </div>

      {error && <div className="rounded-2xl border border-rose-800/40 bg-rose-950/20 px-4 py-3 text-sm text-rose-300">{error}</div>}
      {admet && <ADMETPanel admet={admet} />}
    </div>
  );
}

