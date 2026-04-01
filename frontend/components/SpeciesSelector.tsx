'use client';

interface SpeciesSelectorProps {
  value: string;
  onChange: (species: string) => void;
}

const species = [
  { id: 'human_indian', label: 'Human (Indian)', icon: '🇮🇳', desc: 'India-calibrated parameters' },
  { id: 'human_western', label: 'Human (Western)', icon: '🌍', desc: 'Standard 70kg defaults' },
  { id: 'rat_wistar', label: 'Rat (Wistar)', icon: '🐀', desc: 'Preclinical model' },
  { id: 'rabbit_nzw', label: 'Rabbit (NZW)', icon: '🐇', desc: 'Preclinical model' },
];

export default function SpeciesSelector({ value, onChange }: SpeciesSelectorProps) {
  return (
    <div>
      <label className="label-text">Species / Population Model</label>
      <div className="grid grid-cols-2 gap-3">
        {species.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => onChange(s.id)}
            className={`p-4 rounded-xl text-left transition-all duration-200 border
              ${value === s.id
                ? 'bg-blue-900/30 border-blue-600 shadow-lg shadow-blue-900/20'
                : 'bg-slate-900/40 border-slate-800 hover:border-slate-700 hover:bg-slate-800/60'
              }`}
          >
            <div className="flex items-center gap-3">
              <span className="text-2xl">{s.icon}</span>
              <div>
                <div className={`font-semibold text-sm ${value === s.id ? 'text-blue-300' : 'text-slate-300'}`}>
                  {s.label}
                </div>
                <div className="text-xs text-slate-500">{s.desc}</div>
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
