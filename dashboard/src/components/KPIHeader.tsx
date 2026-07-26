"use client";

import { useEffect, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell, PieChart, Pie } from "recharts";
import { Shield, Users, Server, Activity, Clock, CheckCircle2 } from "lucide-react";

export default function KPIHeader() {
  const [metrics, setMetrics] = useState<any>(null);

  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    const fetchMetrics = () => {
      fetch(`${API_URL}/metrics/summary`)
        .then(res => res.json())
        .then(data => setMetrics(data))
        .catch(err => console.error("Failed to fetch metrics summary", err));
    };

    fetchMetrics();
    const interval = setInterval(fetchMetrics, 5000);
    return () => clearInterval(interval);
  }, [API_URL]);

  if (!metrics) {
    return (
      <div className="w-full h-24 bg-slate-900 border-b border-slate-800 flex items-center justify-center text-slate-500 animate-pulse">
        Initializing SOC Telemetry...
      </div>
    );
  }

  // Bar Chart Data
  const breakdownData = [
    {
      name: "Alerts",
      ALLOW: metrics.alert_breakdown_1h.ALLOW,
      WARNING: metrics.alert_breakdown_1h.ABSTAIN_ESCALATE,
      CRITICAL: metrics.alert_breakdown_1h.AUTO_BLOCK
    }
  ];

  // Gauge Chart Data using PieChart
  const riskValue = metrics.aggregate_risk_score;
  const gaugeData = [
    { name: "Risk", value: riskValue, fill: riskValue > 0.7 ? "#ef4444" : riskValue > 0.3 ? "#f59e0b" : "#10b981" },
    { name: "Safe", value: 1 - riskValue, fill: "#334155" }
  ];

  return (
    <div className="w-full bg-slate-950 border-b border-slate-800 p-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-4">
      {/* KPI Cards */}
      <div className="bg-slate-900/50 p-3 rounded-lg border border-slate-800/50 flex items-center gap-3">
        <div className="p-2 bg-blue-500/10 text-blue-400 rounded-md"><Users size={20} /></div>
        <div>
          <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Identities</div>
          <div className="text-xl font-bold text-slate-100">{metrics.total_monitored_identities}</div>
        </div>
      </div>

      <div className="bg-slate-900/50 p-3 rounded-lg border border-slate-800/50 flex items-center gap-3">
        <div className="p-2 bg-indigo-500/10 text-indigo-400 rounded-md"><Server size={20} /></div>
        <div>
          <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Assets</div>
          <div className="text-xl font-bold text-slate-100">{metrics.total_monitored_assets}</div>
        </div>
      </div>

      <div className="bg-slate-900/50 p-3 rounded-lg border border-slate-800/50 flex items-center gap-3">
        <div className="p-2 bg-emerald-500/10 text-emerald-400 rounded-md"><Activity size={20} /></div>
        <div>
          <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Active (5m)</div>
          <div className="text-xl font-bold text-slate-100">{metrics.active_sessions_5m}</div>
        </div>
      </div>

      {/* 1-Hour Breakdown Stacked Bar */}
      <div className="bg-slate-900/50 p-3 rounded-lg border border-slate-800/50 flex flex-col justify-center">
        <div className="flex justify-between items-center mb-1">
          <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">1H Alert Vol</div>
          <div className="text-[10px] text-slate-500">{metrics.alert_breakdown_1h.ALLOW + metrics.alert_breakdown_1h.ABSTAIN_ESCALATE + metrics.alert_breakdown_1h.AUTO_BLOCK} Total</div>
        </div>
        <div className="h-6 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart layout="vertical" data={breakdownData} margin={{ top: 0, right: 0, bottom: 0, left: 0 }}>
              <XAxis type="number" hide />
              <YAxis dataKey="name" type="category" hide />
              <Tooltip cursor={{fill: 'transparent'}} contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", fontSize: '10px' }} />
              <Bar dataKey="ALLOW" stackId="a" fill="#10b981" />
              <Bar dataKey="WARNING" stackId="a" fill="#f59e0b" />
              <Bar dataKey="CRITICAL" stackId="a" fill="#ef4444" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* System Risk Posture */}
      <div className="bg-slate-900/50 p-3 rounded-lg border border-slate-800/50 flex items-center justify-between">
        <div>
          <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Risk Posture</div>
          <div className={`text-xl font-bold ${riskValue > 0.7 ? "text-red-500" : riskValue > 0.3 ? "text-amber-500" : "text-emerald-500"}`}>
            {(riskValue * 100).toFixed(1)}%
          </div>
        </div>
        <div className="h-12 w-12 relative">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={gaugeData}
                cx="50%"
                cy="50%"
                innerRadius={15}
                outerRadius={22}
                startAngle={180}
                endAngle={0}
                dataKey="value"
                stroke="none"
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Model Freshness */}
      <div className="bg-slate-900/50 p-2 rounded-lg border border-slate-800/50 flex flex-col justify-center gap-1">
        <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider mb-1">Engine Health</div>
        <div className="flex items-center justify-between text-[9px] text-slate-300">
          <div className="flex items-center gap-1"><CheckCircle2 size={10} className="text-emerald-500" /> Graph</div>
          <span className="text-slate-500 font-mono truncate max-w-[60px]">{metrics.model_freshness.graph_engine?.timestamp?.substring(11, 19) || "N/A"}</span>
        </div>
        <div className="flex items-center justify-between text-[9px] text-slate-300">
          <div className="flex items-center gap-1"><CheckCircle2 size={10} className="text-emerald-500" /> Cognitive</div>
          <span className="text-slate-500 font-mono truncate max-w-[60px]">{metrics.model_freshness.autoencoder?.timestamp?.substring(11, 19) || "N/A"}</span>
        </div>
        <div className="flex items-center justify-between text-[9px] text-slate-300">
          <div className="flex items-center gap-1"><CheckCircle2 size={10} className="text-emerald-500" /> Classifier</div>
          <span className="text-slate-500 font-mono truncate max-w-[60px]">{metrics.model_freshness.classifier?.timestamp?.substring(11, 19) || "N/A"}</span>
        </div>
      </div>

    </div>
  );
}
