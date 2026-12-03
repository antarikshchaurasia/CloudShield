import React, { useState } from 'react';
import { monitoringApi } from '../services/api';
import { Zap, AlertOctagon, Cpu, Clock, CheckCircle } from 'lucide-react';

export const SimulationPanel = ({ onSimulationChange }) => {
  const [loading, setLoading] = useState(false);
  const [currentMode, setCurrentMode] = useState('healthy');
  const [feedback, setFeedback] = useState(null);

  const handleSimulate = async (mode) => {
    setLoading(true);
    setFeedback(null);
    try {
      await monitoringApi.simulate(mode);
      setCurrentMode(mode);
      setFeedback({ type: 'success', message: `Simulation mode switched to: ${mode.toUpperCase()}` });
      if (onSimulationChange) onSimulationChange();
    } catch (err) {
      setFeedback({ type: 'error', message: 'Failed to update simulation state' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="cyber-card p-4 mb-6 border-indigo-500/30">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-2.5">
          <Zap size={18} className="text-indigo-400" />
          <h3 className="text-sm font-semibold text-white">Live Simulation Control Panel</h3>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <button onClick={() => handleSimulate('healthy')} disabled={loading} className="btn-cyber-dark text-xs">
            <CheckCircle size={14} className="text-emerald-400" />
            Healthy
          </button>
          <button onClick={() => handleSimulate('unhealthy')} disabled={loading} className="btn-cyber-dark text-xs">
            <AlertOctagon size={14} className="text-rose-400" />
            Outage (500)
          </button>
          <button onClick={() => handleSimulate('high_cpu')} disabled={loading} className="btn-cyber-dark text-xs">
            <Cpu size={14} className="text-orange-400" />
            High CPU
          </button>
          <button onClick={() => handleSimulate('high_latency')} disabled={loading} className="btn-cyber-dark text-xs">
            <Clock size={14} className="text-amber-400" />
            High Latency
          </button>
        </div>
      </div>
      {feedback && (
        <p className="text-xs font-mono mt-2 text-cyan-300">{feedback.message}</p>
      )}
    </div>
  );
};
