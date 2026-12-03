import React, { useState } from 'react';
import { Activity } from 'lucide-react';

export const IncidentsPage = () => {
  const [selectedIncident] = useState('INC-8041');

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-white tracking-tight">Incident Management</h1>
          <p className="text-xs text-slate-400 mt-1">
            Investigate, prioritize, and orchestrate controlled recovery for operational anomalies.
          </p>
        </div>
        <button className="btn-cyan text-xs">
          <Activity size={14} />
          <span>Run Diagnostics Probe</span>
        </button>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-rose-300">OPEN INCIDENTS</span><p className="text-2xl font-bold text-rose-400 mt-1">4</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">MTTD</span><p className="text-2xl font-bold text-white mt-1">4.2m</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">MTTR</span><p className="text-2xl font-bold text-white mt-1">18.5m</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">ACTIVE SELECTION</span><p className="text-xl font-bold text-cyan-400 mt-1">{selectedIncident}</p></div>
      </div>
    </div>
  );
};
