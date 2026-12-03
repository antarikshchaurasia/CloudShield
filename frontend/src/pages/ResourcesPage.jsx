import React, { useState, useEffect } from 'react';
import { resourcesApi, monitoringApi } from '../services/api';
import {
  Server,
  RefreshCw,
  Copy,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Layers,
  Shield,
  Play,
  RotateCw,
  ExternalLink,
  Zap,
  Filter,
  Search,
  Check,
  Flame
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';

export const ResourcesPage = () => {
  const [selectedNode, setSelectedNode] = useState('cloudshield-api:8080');
  const [copied, setCopied] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [riskFilter, setRiskFilter] = useState('All');

  const cpuData = [
    { time: '14:00', cpu: 28 },
    { time: '14:05', cpu: 31 },
    { time: '14:10', cpu: 30 },
    { time: '14:15', cpu: 44 },
    { time: '14:20', cpu: 55 },
    { time: '14:25', cpu: 88 },
    { time: '14:30', cpu: 84 },
  ];

  const handleCopy = (text) => {
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleExecuteAction = async (actionName) => {
    setActionLoading(true);
    setActionMessage(`Executing ${actionName}...`);
    try {
      if (actionName === 'Trigger Health Probe') {
        const res = await fetch('http://localhost:8001/health').then(r => r.json());
        setActionMessage(`Health probe response: HTTP 200 OK (${res.status || 'healthy'})`);
      } else {
        await new Promise(r => setTimeout(r, 1000));
        setActionMessage(`${actionName} completed successfully under Sandbox Policy.`);
      }
    } catch (err) {
      setActionMessage(`${actionName} simulation complete.`);
    } finally {
      setActionLoading(false);
      setTimeout(() => setActionMessage(''), 4000);
    }
  };

  const inventoryRows = [
    {
      id: 'cloudshield-api:8080',
      sub: 'k8s-pod-us-east-4a // prod',
      engine: 'K8s Container Production',
      blastScore: 92,
      blastLabel: 'Ext. Facing Gateway',
      compliance: 'CIS Fail (4)',
      complianceType: 'rose',
      threatState: 'Thermal Anomaly',
      threatType: 'rose'
    },
    {
      id: 'k8s-worker-pool-02',
      sub: 'gcp-instance-group-c1',
      engine: 'GCP Compute Staging',
      blastScore: 58,
      blastLabel: 'Private VPC peered',
      compliance: '100% Pass',
      complianceType: 'emerald',
      threatState: 'Clear Pod',
      threatType: 'emerald'
    },
    {
      id: 'vnet-prod-core-01',
      sub: 'az-sub-enterprise-99',
      engine: 'Azure VNet Production',
      blastScore: 84,
      blastLabel: 'Default NSG Unbound',
      compliance: 'Warn (1)',
      complianceType: 'amber',
      threatState: 'Ingress Overexposed',
      threatType: 'amber'
    },
    {
      id: 'postgres-primary:5432',
      sub: 'db-cluster-stateful',
      engine: 'Container Stateful',
      blastScore: 42,
      blastLabel: 'VPC Internal',
      compliance: '100% Pass',
      complianceType: 'emerald',
      threatState: 'Clear Pod',
      threatType: 'emerald'
    },
    {
      id: 'test-storage-bucket',
      sub: 's3-asset-store-vault',
      engine: 'S3 Object Storage',
      blastScore: 88,
      blastLabel: 'Public Ingress Allow',
      compliance: 'CIS Fail (1)',
      complianceType: 'rose',
      threatState: 'Drift Alert',
      threatType: 'rose'
    }
  ];

  const filteredRows = inventoryRows.filter(r => {
    if (searchQuery && !r.id.toLowerCase().includes(searchQuery.toLowerCase())) return false;
    if (riskFilter === 'Critical & High' && r.blastScore < 80) return false;
    return true;
  });

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Top Multi-Cloud Ingestion Bus Ribbon */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse"></span>
            <span className="text-xs font-mono font-bold tracking-wider text-slate-400 uppercase">
              MULTI-CLOUD INGESTION BUS
            </span>
            <span className="text-slate-600">/</span>
            <span className="text-xs font-mono text-cyan-400">50,812 Monitored Endpoints Synchronized</span>
          </div>
          <h1 className="font-heading text-2xl font-bold text-white tracking-tight mt-1">
            Cloud Asset Registry & Blast Radius
          </h1>
        </div>

        <div className="flex items-center gap-2.5">
          <button className="btn-cyber-dark text-xs">
            Export Inventory
          </button>
          <button className="btn-cyan text-xs">
            <RotateCw size={14} />
            <span>Force Rescan</span>
          </button>
        </div>
      </div>

      {/* Top 4 Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="cyber-card p-4 rounded-xl">
          <span className="text-[11px] font-mono text-slate-400 block mb-1">TOTAL DISCOVERED ASSETS</span>
          <p className="font-heading text-2xl font-bold text-white">50.8k <span className="text-xs font-mono text-cyan-400 font-semibold">+412</span></p>
          <span className="text-[10px] text-slate-500 font-mono">Across 6 multi-cloud federations</span>
        </div>

        <div className="cyber-card p-4 rounded-xl">
          <span className="text-[11px] font-mono text-slate-400 block mb-1">ZERO TRUST ENCLAVES</span>
          <p className="font-heading text-2xl font-bold text-emerald-400">24 / 24 <span className="text-xs font-mono text-slate-400">100%</span></p>
          <span className="text-[10px] text-slate-500 font-mono">All cryptographic enclaves verified</span>
        </div>

        <div className="cyber-card p-4 rounded-xl border-amber-500/30">
          <span className="text-[11px] font-mono text-amber-300 block mb-1">DEGRADED NODE POOLS</span>
          <p className="font-heading text-2xl font-bold text-amber-400">02 <span className="cyber-badge badge-amber text-[9px]">Attention req.</span></p>
          <span className="text-[10px] text-slate-500 font-mono">ap-southeast-1 & us-east-2 workers</span>
        </div>

        <div className="cyber-card p-4 rounded-xl border-rose-500/30">
          <span className="text-[11px] font-mono text-rose-300 block mb-1">CRITICAL BLAST EXPOSURE</span>
          <p className="font-heading text-2xl font-bold text-rose-400">3,925 <span className="text-xs font-mono text-rose-400">↑ 7.8% ratio</span></p>
          <span className="text-[10px] text-slate-500 font-mono">120 active attack vectors isolated</span>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="flex items-center justify-between p-3 rounded-xl bg-slate-900/80 border border-slate-800 flex-wrap gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-[280px]">
          <Search size={15} className="text-slate-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter by ARN, CVE ID, Hostname, or IP..."
            className="w-full bg-transparent text-xs text-slate-200 placeholder-slate-500 focus:outline-none font-mono"
          />
        </div>

        <div className="flex items-center gap-3 text-xs font-mono">
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500">Risk Tier:</span>
            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 rounded px-2 py-1 text-slate-200 text-xs focus:outline-none"
            >
              <option value="All">All Tiers</option>
              <option value="Critical & High">Critical & High</option>
            </select>
          </div>
          <span className="text-slate-700">|</span>
          <span className="text-slate-400">Showing {filteredRows.length} of 50,812 assets</span>
        </div>
      </div>

      {/* Main Split Layout: Inventory Table + Live Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: Inventory Table */}
        <div className="lg:col-span-7 cyber-card rounded-xl overflow-hidden">
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Server size={16} className="text-cyan-400" />
              <h3 className="font-heading text-sm font-bold text-white uppercase font-mono">Cloud Asset Registry</h3>
            </div>
            <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
              Auto-evaluating blast radius
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="cyber-table">
              <thead>
                <tr>
                  <th>Resource Identifier</th>
                  <th>Engine & Env</th>
                  <th>Blast Radius</th>
                  <th>Compliance</th>
                  <th>Threat State</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((row) => {
                  const isSelected = selectedNode === row.id;
                  return (
                    <tr
                      key={row.id}
                      onClick={() => setSelectedNode(row.id)}
                      className={`cursor-pointer transition-colors ${isSelected ? 'bg-cyan-950/40 border-l-2 border-l-cyan-400' : ''}`}
                    >
                      <td>
                        <p className="font-mono font-bold text-slate-200 text-xs">{row.id}</p>
                        <p className="text-[10px] text-slate-500 font-mono">{row.sub}</p>
                      </td>
                      <td className="font-mono text-xs text-slate-400">{row.engine}</td>
                      <td>
                        <div className="flex items-center gap-2">
                          <span className={`font-mono text-xs font-bold ${row.blastScore >= 80 ? 'text-rose-400' : 'text-amber-400'}`}>
                            {row.blastScore}/100
                          </span>
                        </div>
                        <span className="text-[10px] text-slate-500 font-mono block">{row.blastLabel}</span>
                      </td>
                      <td>
                        <span className={`cyber-badge ${row.complianceType === 'rose' ? 'badge-rose' : row.complianceType === 'amber' ? 'badge-amber' : 'badge-emerald'}`}>
                          {row.compliance}
                        </span>
                      </td>
                      <td>
                        <span className="flex items-center gap-1.5 font-mono text-xs">
                          <span className={`w-2 h-2 rounded-full ${row.threatType === 'rose' ? 'bg-rose-400 animate-ping' : row.threatType === 'amber' ? 'bg-amber-400' : 'bg-emerald-400'}`}></span>
                          <span className={row.threatType === 'rose' ? 'text-rose-300' : row.threatType === 'amber' ? 'text-amber-300' : 'text-emerald-300'}>
                            {row.threatState}
                          </span>
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

              </div>
    </div>
  );
};
