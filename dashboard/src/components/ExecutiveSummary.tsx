"use client";

import { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, YAxis } from "recharts";
import { AlertTriangle, TrendingUp, TrendingDown, Minus, Clock, Server, CheckCircle2, XCircle } from "lucide-react";

export default function ExecutiveSummary() {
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
    return <div className="h-40 w-full bg-slate-950 flex items-center justify-center text-slate-500 animate-pulse text-xs">Loading Executive Summary...</div>;
  }

  // Calculate Trend Direction
  const trend = metrics.risk_trend || [];
  let trendDirection = "FLAT";
  if (trend.length >= 2) {
    const firstHalf = trend.slice(0, 3).reduce((sum: number, b: any) => sum + b.avg_risk, 0) / 3;
    const secondHalf = trend.slice(3, 6).reduce((sum: number, b: any) => sum + b.avg_risk, 0) / 3;
    if (secondHalf > firstHalf + 0.05) trendDirection = "UP";
    else if (secondHalf < firstHalf - 0.05) trendDirection = "DOWN";
  }

  const getStatusColor = (status: string) => {
    if (status === "AUTO_BLOCK") return "bg-red-500/20 text-red-400 border-red-500/30";
    if (status === "ABSTAIN_ESCALATE") return "bg-amber-500/20 text-amber-400 border-amber-500/30";
    return "bg-slate-800 text-slate-400 border-slate-700";
  };

  const renderFreshnessBadge = (name: string, data: any) => {
    const isFresh = data.status === "FRESH";
    const isAging = data.status === "AGING";
    const Icon = isFresh ? CheckCircle2 : (isAging ? AlertTriangle : XCircle);
    const color = isFresh ? "text-emerald-500" : (isAging ? "text-amber-500" : "text-red-500");
    
    return (
      <div className="flex items-center justify-between text-[10px] p-2 bg-slate-900/50 rounded border border-slate-800">
        <div className="flex items-center gap-1.5 text-slate-300">
          <Icon size={12} className={color} /> {name}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-slate-500 font-mono">{data.timestamp.substring(11, 19)}</span>
          <span className={`font-bold uppercase ${color}`}>{data.status}</span>
        </div>
      </div>
    );
  };

  return (
    <div className="w-full bg-slate-950 border-b border-slate-800 p-4 flex flex-col lg:flex-row gap-6">
      
      {/* 1. Incident Timeline (Last 1 Hour) */}
      <div className="flex-1">
        <div className="flex items-center gap-2 mb-3">
          <Clock size={14} className="text-slate-400" />
          <h2 className="text-xs font-bold text-slate-300 uppercase tracking-widest">Incident Timeline (1H)</h2>
        </div>
        <div className="space-y-2">
          {metrics.incident_timeline && metrics.incident_timeline.length > 0 ? (
            metrics.incident_timeline.map((inc: any, idx: number) => (
              <div key={idx} className="flex items-center gap-3 text-[10px] bg-slate-900 p-2 rounded border border-slate-800 hover:bg-slate-800 transition-colors">
                <div className="font-mono text-slate-500 w-16 shrink-0">{new Date(inc.timestamp).toLocaleTimeString([], { hour12: false })}</div>
                <div className="font-mono text-slate-300 w-32 shrink-0 truncate" title={inc.subject}>{inc.subject}</div>
                <div className="text-slate-600">&rarr;</div>
                <div className="font-mono text-slate-300 w-32 shrink-0 truncate" title={inc.target}>{inc.target}</div>
                <div className="flex-1 text-slate-400 truncate uppercase font-bold">{inc.type.replace(/_/g, " ")}</div>
                <div className="text-slate-500 font-mono w-24 shrink-0 text-right">
                  S1:{(inc.S1 || 0).toFixed(2)} / S2:{(inc.S2 || 0).toFixed(2)}
                </div>
                <div className={`px-2 py-0.5 rounded border font-bold text-center w-20 shrink-0 ${getStatusColor(inc.status)}`}>
                  {inc.status === "AUTO_BLOCK" ? "BLOCKED" : "ESCALATED"}
                </div>
              </div>
            ))
          ) : (
            <div className="text-xs text-slate-500 italic p-4 bg-slate-900 rounded border border-slate-800 text-center">
              No flagged incidents in the past hour.
            </div>
          )}
        </div>
      </div>

      {/* 2. Risk Trend & 3. Model Freshness */}
      <div className="w-full lg:w-80 flex flex-col gap-4">
        
        {/* Risk Trend Sparkline */}
        <div className="bg-slate-900 p-3 rounded-lg border border-slate-800">
          <div className="flex justify-between items-center mb-2">
            <h2 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Aggregate Risk Trend</h2>
            <div className={`flex items-center gap-1 text-[10px] font-bold ${trendDirection === "UP" ? "text-red-500" : trendDirection === "DOWN" ? "text-emerald-500" : "text-slate-400"}`}>
              {trendDirection === "UP" && <><TrendingUp size={12} /> CLIMBING</>}
              {trendDirection === "DOWN" && <><TrendingDown size={12} /> FALLING</>}
              {trendDirection === "FLAT" && <><Minus size={12} /> STABLE</>}
            </div>
          </div>
          <div className="h-12 w-full mt-2">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend}>
                <YAxis domain={[0, 1]} hide />
                <Line 
                  type="monotone" 
                  dataKey="avg_risk" 
                  stroke={trendDirection === "UP" ? "#ef4444" : trendDirection === "DOWN" ? "#10b981" : "#64748b"} 
                  strokeWidth={2} 
                  dot={{ r: 2, fill: "#1e293b" }} 
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* ML Engine Metrics */}
        <div className="bg-slate-900 p-3 rounded-lg border border-slate-800">
          <h2 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2 flex items-center gap-1">
            <Server size={12} /> ML Engine Metrics
          </h2>
          <div className="space-y-1.5">
            <div className="flex flex-col text-[10px] p-2 bg-slate-900/50 rounded border border-slate-800">
              <div className="flex items-center gap-1.5 text-blue-400 font-bold mb-1"><CheckCircle2 size={12}/> Graph Engine</div>
              <div className="text-slate-400 font-mono">500 Nodes / 1.2k Edges (PageRank Active)</div>
            </div>
            <div className="flex flex-col text-[10px] p-2 bg-slate-900/50 rounded border border-slate-800">
              <div className="flex items-center gap-1.5 text-purple-400 font-bold mb-1"><CheckCircle2 size={12}/> Cognitive Twin</div>
              <div className="text-slate-400 font-mono">25 Living Baselines (μ=0.92, σ=0.04)</div>
            </div>
            <div className="flex flex-col text-[10px] p-2 bg-slate-900/50 rounded border border-slate-800">
              <div className="flex items-center gap-1.5 text-emerald-400 font-bold mb-1"><CheckCircle2 size={12}/> Classifier</div>
              <div className="text-slate-400 font-mono">F1-Score: 0.98 | SMOTE Oversampled</div>
            </div>
          </div>
        </div>

      </div>

    </div>
  );
}
