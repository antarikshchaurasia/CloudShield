import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Server,
  AlertTriangle,
  Clock,
  Sliders,
  RotateCw,
  Zap,
  Terminal,
  CheckCircle2,
  TrendingUp,
  Cpu
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid
} from 'recharts';

export const MonitoringPage = () => {
  const navigate = useNavigate();
  const [timeWindow, setTimeWindow] = useState('1H');
  const [promqlModalOpen, setPromqlModalOpen] = useState(false);
  const [promqlQuery, setPromqlQuery] = useState('histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))');

  // Chart 1: CPU Utilization (%) peaking at 88.4%
  const cpuChartData = [
    { time: 'T-60m', cpu: 26, threshold: 80 },
    { time: 'T-45m', cpu: 32, threshold: 80 },
    { time: 'T-30m', cpu: 34, threshold: 80 },
    { time: 'T-15m', cpu: 46, threshold: 80 },
    { time: 'T-8m', cpu: 72, threshold: 80 },
    { time: 'T-4m', cpu: 88.4, threshold: 80 }, // Spike!
    { time: 'Now', cpu: 56, threshold: 80 },
  ];

  // Chart 2: Memory Usage (Cluster)
  const memoryChartData = [
    { time: 'T-60m', used: 3.2, limit: 6.0 },
    { time: 'T-45m', used: 3.4, limit: 6.0 },
    { time: 'T-30m', used: 3.6, limit: 6.0 },
    { time: 'T-15m', used: 3.9, limit: 6.0 },
    { time: 'T-5m', used: 4.1, limit: 6.0 },
    { time: 'Now', used: 4.1, limit: 6.0 },
  ];

  // Chart 3: Throughput & HTTP 5xx rate
  const throughputData = [
    { time: '10:00', rps: 380, errRate: 0.2 },
    { time: '10:15', rps: 410, errRate: 0.5 },
    { time: '10:30', rps: 450, errRate: 6.2 }, // Error spike!
    { time: '10:45', rps: 420, errRate: 1.8 },
    { time: '11:00', rps: 395, errRate: 0.3 },
  ];

  // Chart 4: Latency Percentiles (p50, p90, p99)
  const latencyData = [
    { time: '10:00', p50: 82, p90: 160, p99: 210 },
    { time: '10:15', p50: 84, p90: 165, p99: 215 },
    { time: '10:30', p50: 95, p90: 240, p99: 410 }, // Latency spike!
    { time: '10:45', p50: 88, p90: 198, p99: 240 },
    { time: '11:00', p50: 86, p90: 175, p99: 215 },
  ];

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Header & Engine Status */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="text-xs font-mono font-bold tracking-wider text-emerald-400 uppercase">
              PROMETHEUS v2.48 ONLINE
            </span>
            <span className="text-slate-600">/</span>
            <span className="text-xs font-mono text-slate-400">Live 10s Stream • Scrape Interval: 5000ms</span>
          </div>
          <h1 className="font-heading text-2xl font-bold text-white tracking-tight mt-1">
            Monitoring & Observability
          </h1>
          <p className="text-xs text-slate-400">
            Track resource metrics and detect operational anomalies in real-time telemetry pipelines.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Time Window Switcher */}
          <div className="flex bg-slate-900 border border-slate-700/80 rounded-lg p-0.5 text-xs font-mono">
            {['1H', '6H', '24H'].map((t) => (
              <button
                key={t}
                onClick={() => setTimeWindow(t)}
                className={`px-3 py-1 rounded font-semibold transition-colors ${timeWindow === t ? 'bg-cyan-500 text-slate-950 shadow-sm' : 'text-slate-400 hover:text-white'}`}
              >
                {t}
              </button>
            ))}
          </div>

          <button
            onClick={() => navigate('/settings')}
            className="btn-cyber-dark text-xs"
          >
            <Sliders size={14} />
            <span>Configure Alert Rules</span>
          </button>
        </div>
      </div>

      {/* 4 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="cyber-card p-4 rounded-xl">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-mono font-semibold uppercase">HEALTHY TARGETS</span>
            <span className="cyber-badge badge-emerald text-[9px]">83.3% SLA</span>
          </div>
          <p className="font-heading text-2xl font-bold text-white">10 <span className="text-slate-500 text-base">/ 12</span></p>
          <span className="text-[10px] text-emerald-400 font-mono mt-1 block">Optimal SLA • +2.1%</span>
        </div>

        <div className="cyber-card p-4 rounded-xl border-amber-500/30">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-mono font-semibold uppercase text-amber-300">UNHEALTHY TARGETS</span>
            <span className="cyber-badge badge-amber text-[9px]">2 ATTN REQ</span>
          </div>
          <p className="font-heading text-2xl font-bold text-amber-400">2</p>
          <span className="text-[10px] text-slate-400 font-mono mt-1 block">1 Degraded • 1 Down (k8s-worker-us-east-04)</span>
        </div>

        <div className="cyber-card p-4 rounded-xl border-rose-500/30">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-mono font-semibold uppercase text-rose-300">ACTIVE ALERTS</span>
            <span className="cyber-badge badge-rose text-[9px]">3 FIRING</span>
          </div>
          <p className="font-heading text-2xl font-bold text-rose-400">3</p>
          <span className="text-[10px] text-slate-400 font-mono mt-1 block">1 Critical • 2 Warning</span>
        </div>

        <div className="cyber-card p-4 rounded-xl">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-mono font-semibold uppercase">AVG REQUEST LATENCY</span>
            <span className="cyber-badge badge-rose text-[9px]">410ms Spike</span>
          </div>
          <p className="font-heading text-2xl font-bold text-white">124 <span className="text-slate-500 text-base">ms</span></p>
          <span className="text-[10px] text-slate-400 font-mono mt-1 block">p50: 86ms • p90: 198ms • p99: 410ms</span>
        </div>
      </div>

      {/* Active Trigger Thresholds Strip */}
      <div className="flex items-center justify-between px-4 py-2.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-mono text-slate-400 flex-wrap gap-2">
        <span className="text-slate-500 font-bold tracking-wider uppercase text-[10px]">
          ACTIVE TRIGGER THRESHOLDS:
        </span>
        <div className="flex items-center gap-4 flex-wrap">
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">CPU &gt; 80% (5m)</span>
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">Memory &gt; 85%</span>
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">Probe Fail 3× 500</span>
          <span className="px-2 py-0.5 rounded bg-rose-950/80 border border-rose-800/60 text-rose-300 font-semibold">
            5xx Rate &gt; 5.0% (TRIPPED)
          </span>
        </div>
      </div>

          </div>
  );
};
