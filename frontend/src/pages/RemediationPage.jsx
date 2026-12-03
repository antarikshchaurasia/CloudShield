import React, { useState } from 'react';
import { Wrench } from 'lucide-react';

export const RemediationPage = () => {
  const [selectedJob, setSelectedJob] = useState('REM-109');
  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">ACTIVE RUNBOOKS</span><p className="text-2xl font-bold text-white">42</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">1-CLICK RATE</span><p className="text-2xl font-bold text-emerald-400">93.3%</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-slate-400">AUTOMATED MTTR</span><p className="text-2xl font-bold text-white">18.5m</p></div>
        <div className="cyber-card p-4 rounded-xl"><span className="text-xs font-mono text-emerald-300">SELECTED JOB</span><p className="text-lg font-bold text-cyan-400 flex items-center gap-2"><Wrench size={16} />{selectedJob}</p></div>
      </div>
    </div>
  );
};
