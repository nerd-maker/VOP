'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';

import { projectApi } from '@/lib/api';
import type { ProjectListItem } from '@/lib/types';

export default function DashboardPage() {
  const [projects, setProjects] = useState<ProjectListItem[]>([]);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadProjects = async () => {
    try {
      const { data } = await projectApi.list();
      setProjects(data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Sign in and create a project to start the workflow.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      await projectApi.create({ name, description: description || undefined });
      setName('');
      setDescription('');
      await loadProjects();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create project');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <section className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="rounded-[32px] border border-slate-800 bg-[radial-gradient(circle_at_top_left,_rgba(56,189,248,0.16),_transparent_34%),linear-gradient(135deg,_rgba(15,23,42,0.98),_rgba(9,14,25,0.94))] p-8 shadow-2xl shadow-slate-950/30">
          <p className="text-xs uppercase tracking-[0.35em] text-cyan-400">Stateful Workflow Platform</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-white sm:text-5xl">
            Project-first PBPK research, built for versioned simulation decisions.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-slate-300">
            VirtualPharma-India now centers the workflow around project workspaces, drug versions,
            batch execution, and comparative insight generation rather than one-off simulation jobs.
          </p>

          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            {[
              { label: 'Projects', value: projects.length.toString().padStart(2, '0') },
              { label: 'Workflow Mode', value: 'Batch' },
              { label: 'Decision Support', value: 'On' },
            ].map((item) => (
              <div key={item.label} className="rounded-2xl border border-slate-800 bg-slate-950/35 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{item.label}</p>
                <p className="mt-3 text-2xl font-semibold text-white">{item.value}</p>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={handleCreate} className="glass-card p-8">
          <p className="text-xs uppercase tracking-[0.3em] text-emerald-400">Create Project</p>
          <h2 className="mt-3 text-2xl font-semibold text-white">Start a new research workspace</h2>
          <p className="mt-3 text-sm leading-6 text-slate-400">
            Every drug, version snapshot, simulation batch, and comparison insight is persisted inside a project.
          </p>

          <div className="mt-8 space-y-5">
            <div>
              <label className="label-text">Project Name</label>
              <input className="input-field" value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div>
              <label className="label-text">Description</label>
              <textarea
                className="input-field min-h-[140px] resize-none"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="What question is this project trying to answer?"
              />
            </div>
          </div>

          {error && <p className="mt-4 text-sm text-rose-400">{error}</p>}

          <button className="btn-primary mt-6 w-full" disabled={submitting}>
            {submitting ? 'Creating workspace...' : 'Create Project'}
          </button>
        </form>
      </section>

      <section className="mt-10">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Workspace Index</p>
            <h2 className="mt-2 text-2xl font-semibold text-white">Existing Projects</h2>
          </div>
        </div>

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {[1, 2, 3].map((index) => (
              <div key={index} className="glass-card h-44 animate-pulse p-6" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <div className="glass-card p-10 text-center">
            <p className="text-lg font-semibold text-white">No projects yet</p>
            <p className="mt-2 text-sm text-slate-400">
              Create one to start building drugs, versions, batch simulations, and comparison insights.
            </p>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((project) => (
              <Link
                key={project.id}
                href={`/projects/${project.id}`}
                className="group rounded-[28px] border border-slate-800 bg-[linear-gradient(135deg,_rgba(9,14,25,0.95),_rgba(18,28,45,0.92))] p-6 transition duration-300 hover:border-cyan-700/50 hover:bg-[linear-gradient(135deg,_rgba(8,22,36,0.98),_rgba(16,31,50,0.96))]"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Project</p>
                    <h3 className="mt-2 text-xl font-semibold text-white group-hover:text-cyan-200">
                      {project.name}
                    </h3>
                  </div>
                  <span className="rounded-full border border-cyan-800/40 bg-cyan-950/30 px-3 py-1 text-xs text-cyan-300">
                    Open
                  </span>
                </div>
                <p className="mt-4 line-clamp-3 min-h-[4.5rem] text-sm leading-6 text-slate-400">
                  {project.description || 'No description yet.'}
                </p>
                <div className="mt-6 grid grid-cols-2 gap-3">
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Drugs</p>
                    <p className="mt-2 text-lg font-semibold text-white">{project.drug_count}</p>
                  </div>
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/35 p-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-slate-500">Batches</p>
                    <p className="mt-2 text-lg font-semibold text-white">{project.batch_count}</p>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
