"use client";

import { Alert } from "../types";
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Cell } from "recharts";
import { AlertTriangle, ShieldCheck, User, Server, Activity, Bot, Cpu } from "lucide-react";
import { useState, useEffect } from "react";

interface IdentityInspectorProps {
  alert: Alert | null;
  onOverride: (id: number) => void;
  onClose: () => void;
}

export default function IdentityInspector({ alert, onOverride, onClose }: IdentityInspectorProps) {
  const [isOverriding, setIsOverriding] = useState(false);
  const [twinData, setTwinData] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"TWIN" | "ACCESS_DELTA" | "EXPLANATION">("TWIN");

  useEffect(() => {
    if (alert?.source_node_id) {
      fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/twin/${alert.source_node_id}?alert_id=${alert.id}`)
        .then(res => res.json())
        .then(data => setTwinData(data))
        .catch(err => console.error("Failed to fetch twin data", err));
    }
  }, [alert]);

  if (!alert) {
    return null; // Don't render if no active selection
  }

  const handleOverride = async () => {
    setIsOverriding(true);
    await onOverride(alert.id);
    setIsOverriding(false);
  };

  const getConfidenceColor = (decision: string) => {
    switch (decision) {
      case "AUTO_BLOCK": return "text-red-500";
      case "ABSTAIN_ESCALATE": return "text-amber-500";
      default: return "text-emerald-500";
    }
  };

  const radarData = twinData ? [
    { subject: "Baseline Dist", A: twinData.baseline.baseline_distance, B: twinData.current_session.baseline_distance },
    { subject: "Cosine Sim", A: twinData.baseline.cosine_similarity, B: twinData.current_session.cosine_similarity },
    { subject: "Peer Div", A: twinData.baseline.peer_divergence, B: twinData.current_session.peer_divergence },
    { subject: "Failure Rate", A: twinData.baseline.failure_rate, B: twinData.current_session.failure_rate },
  ] : [];

  const radarColor = alert.gate_decision === "AUTO_BLOCK" ? "#ef4444" : alert.gate_decision === "ABSTAIN_ESCALATE" ? "#f59e0b" : "#10b981";

  return (
    <div className="flex flex-col h-full max-h-[700px] bg-slate-900 border-l border-slate-700 shadow-2xl relative">
      <button 
        onClick={onClose}
        className="absolute top-4 right-4 text-slate-400 hover:text-white bg-slate-800 rounded-md px-2 py-1 text-xs font-bold"
      >
        CLOSE
      </button>

      {/* Header Profile */}
      <div className="p-6 border-b border-slate-800 bg-slate-950">
        <div className="flex items-center gap-4 mb-4 mt-2">
          <div className="w-12 h-12 rounded-full bg-slate-800 flex items-center justify-center border border-slate-700">
            {alert.physics_report?.entity_type === "service_account" ? (
              <Bot size={24} className="text-blue-400" />
            ) : alert.physics_report?.entity_type === "edge_device" ? (
              <Cpu size={24} className="text-slate-400" />
            ) : (
              <User size={24} className="text-slate-400" />
            )}
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-100">{alert.source_node_id}</h2>
            <div className="text-xs text-slate-400 font-mono flex flex-wrap items-center gap-2 mt-1">
              <span className="px-2 py-0.5 bg-slate-800 rounded-md border border-slate-700">ID: {alert.source_node_id.split('_').pop()}</span>
              
              {alert.physics_report?.entity_type && (
                <span className={`px-2 py-0.5 rounded-md font-bold text-[10px] uppercase border ${
                  alert.physics_report.entity_type === 'user' ? 'bg-slate-800 text-slate-400 border-slate-700' :
                  alert.physics_report.entity_type === 'service_account' ? 'bg-blue-900/30 text-blue-400 border-blue-800' :
                  'bg-slate-700 text-slate-300 border-slate-600'
                }`}>
                  {alert.physics_report.entity_type.replace('_', ' ')}
                </span>
              )}

              {alert.attack_type && alert.attack_type !== "NORMAL" && (
                <span className="text-red-400 font-bold uppercase ml-auto">{alert.attack_type.replace(/_/g, " ")}</span>
              )}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg">
            <div className="text-[10px] text-slate-500 uppercase font-bold">Gate Decision</div>
            <div className={`text-lg font-bold ${getConfidenceColor(alert.gate_decision)}`}>
              {alert.gate_decision}
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg">
            <div className="text-[10px] text-slate-500 uppercase font-bold">Risk Score</div>
            <div className="text-lg font-bold text-slate-200">
              {(alert.confidence * 100).toFixed(1)}%
            </div>
          </div>
        </div>

        {alert.gate_decision !== "ALLOW" && !alert.is_overridden && (
          <button
            onClick={handleOverride}
            disabled={isOverriding}
            className="w-full mt-4 px-3 py-2 bg-blue-600/20 hover:bg-blue-600/40 text-blue-400 border border-blue-600/50 text-xs font-bold uppercase tracking-widest rounded-md transition-colors disabled:opacity-50"
          >
            {isOverriding ? "Overriding..." : "Break Glass Override"}
          </button>
        )}
        {alert.is_overridden && (
          <div className="w-full mt-4 px-3 py-2 bg-blue-500/10 text-blue-400 border border-blue-500/50 text-xs font-bold uppercase tracking-widest rounded-md text-center">
            Manager Override Active
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 bg-slate-950">
        <button 
          onClick={() => setActiveTab("TWIN")}
          className={`flex-1 py-3 text-xs font-bold tracking-wider uppercase transition-colors ${activeTab === "TWIN" ? "text-blue-400 border-b-2 border-blue-400" : "text-slate-500 hover:text-slate-300"}`}
        >
          Twin Profile
        </button>
        <button 
          onClick={() => setActiveTab("ACCESS_DELTA")}
          className={`flex-1 py-3 text-xs font-bold tracking-wider uppercase transition-colors ${activeTab === "ACCESS_DELTA" ? "text-blue-400 border-b-2 border-blue-400" : "text-slate-500 hover:text-slate-300"}`}
        >
          Access Delta
        </button>
        <button 
          onClick={() => setActiveTab("EXPLANATION")}
          className={`flex-1 py-3 text-xs font-bold tracking-wider uppercase transition-colors ${activeTab === "EXPLANATION" ? "text-blue-400 border-b-2 border-blue-400" : "text-slate-500 hover:text-slate-300"}`}
        >
          Physics
        </button>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-4 bg-slate-900">
        
        {activeTab === "TWIN" && (
          <div className="h-full flex flex-col">
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Digital Twin Behavioral Radar</h3>
            <p className="text-[10px] text-slate-500 mb-4">Compares the subject's long-term historical baseline against the active session vectors.</p>
            <div className="flex-1 min-h-[250px]">
              {twinData ? (
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="70%" data={radarData}>
                    <PolarGrid stroke="#334155" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 1]} tick={false} axisLine={false} />
                    <Radar name="Baseline Profile" dataKey="A" stroke="#64748b" fill="#64748b" fillOpacity={0.1} strokeDasharray="3 3" />
                    <Radar name="Active Session" dataKey="B" stroke={radarColor} fill={radarColor} fillOpacity={0.5} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #1e293b", borderRadius: "8px" }}
                      itemStyle={{ color: "#f8fafc", fontSize: '12px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 10 }} />
                  </RadarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-slate-600 text-xs animate-pulse">
                  Loading Twin Profile...
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === "ACCESS_DELTA" && (
          <div>
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Target Access Topography</h3>
            
            <div className="mb-6">
              <div className="text-[10px] font-bold text-emerald-500 uppercase tracking-wider mb-2 flex items-center gap-2">
                <ShieldCheck size={12} /> Baseline (Historical)
              </div>
              <div className="space-y-2">
                <div className="flex items-center justify-between bg-slate-800/30 p-2 rounded border border-slate-700/50">
                  <span className="text-xs text-slate-300 font-mono">server_prod_01</span>
                  <span className="text-[10px] text-slate-500">Frequent (94%)</span>
                </div>
                <div className="flex items-center justify-between bg-slate-800/30 p-2 rounded border border-slate-700/50">
                  <span className="text-xs text-slate-300 font-mono">repo_core_01</span>
                  <span className="text-[10px] text-slate-500">Frequent (82%)</span>
                </div>
              </div>
            </div>

            <div>
              <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                <Activity size={12} /> Current Session Target
              </div>
              <div className={`flex items-center justify-between p-2 rounded border ${alert.gate_decision === "ALLOW" ? "bg-emerald-950/20 border-emerald-900/50" : "bg-red-950/20 border-red-900/50"}`}>
                <div className="flex items-center gap-2">
                  <Server size={14} className={alert.gate_decision === "ALLOW" ? "text-emerald-400" : "text-red-400"} />
                  <span className={`text-xs font-bold font-mono ${alert.gate_decision === "ALLOW" ? "text-emerald-200" : "text-red-200"}`}>{alert.target_node_id}</span>
                </div>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${alert.gate_decision === "ALLOW" ? "text-emerald-400 bg-emerald-950" : "text-red-400 bg-red-950"}`}>
                  {alert.gate_decision === "ALLOW" ? "VALIDATED" : "UNEXPECTED"}
                </span>
              </div>
            </div>
          </div>
        )}

        {activeTab === "EXPLANATION" && (
          <div className="flex flex-col gap-6">
            
            {/* 1. Gate Logic Explanation */}
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Gate Logic</h3>
              <div className="bg-slate-950 p-3 rounded-md border border-slate-800 font-mono text-[10px] text-slate-300 space-y-1">
                <div className="flex justify-between">
                  <span>S1 (Structural) = {(alert.S1 || 0.0).toFixed(2)} {alert.S1 && alert.S1 > 0.7 ? "> 0.70 ✗" : "< 0.70 ✓"}</span>
                </div>
                <div className="flex justify-between">
                  <span>S2 (Behavioral) = {(alert.S2 || 0.0).toFixed(2)} {alert.S2 && alert.S2 > 0.7 ? "> 0.70 ✗" : "< 0.70 ✓"}</span>
                </div>
                <div className="mt-2 pt-2 border-t border-slate-800 text-slate-400 font-bold">
                  {alert.gate_decision === "ALLOW" ? "Both below threshold → ALLOW" : alert.gate_decision === "AUTO_BLOCK" ? "Severe threshold breach → AUTO_BLOCK" : "Single engine triggered → ABSTAIN & ESCALATE"}
                </div>
              </div>
            </div>

            {/* 2. Analysis Summary */}
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Analysis Summary</h3>
              <div className="space-y-2 text-xs text-slate-300 leading-relaxed">
                <p>
                  <strong className="text-slate-200">Structural Analysis (S1): {(alert.S1 || 0.0).toFixed(2)} — </strong> 
                  {alert.S1 && alert.S1 > 0.7 ? "High topological anomaly detected. Subject is crossing established access boundaries or moving laterally in unexpected paths." : "No major topological anomaly. Access graph falls within expected communities of interest."}
                </p>
                <p>
                  <strong className="text-slate-200">Behavioral Analysis (S2): {(alert.S2 || 0.0).toFixed(2)} — </strong> 
                  {alert.S2 && alert.S2 > 0.7 ? "High behavioral deviation. Features (speed, latency, dwell time) deviate significantly from the baseline digital twin profile." : "Normal behavioral patterns. Session matches expected human typing cadences and network latencies."}
                </p>
              </div>
            </div>

            {/* 3. SHAP Chart */}
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Feature Impact (SHAP)</h3>
              {(!alert.shap_values || Object.keys(alert.shap_values).length === 0) ? (
                <div className="text-xs text-slate-500 italic">No SHAP explanation data available for this event.</div>
              ) : (
                <div className="h-40 w-full mt-2">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart layout="vertical" data={
                      Object.entries(alert.shap_values).map(([k, v]) => {
                        const labels: Record<string, string> = {
                          "v_GNN": "Structural Topology",
                          "v_Cog": "Cognitive Entropy",
                          "v_TwinDev": "Twin Deviation",
                          "v_Ctx": "Business Context",
                          "v_Env": "Geographic Risk",
                          "v_COI": "Access Boundary"
                        };
                        return { name: labels[k] || k, val: v };
                      })
                    } margin={{ top: 0, right: 20, left: -20, bottom: 0 }}>
                      <XAxis type="number" hide />
                      <YAxis dataKey="name" type="category" tick={{ fill: "#94a3b8", fontSize: 10 }} axisLine={false} tickLine={false} width={100} />
                      <Tooltip 
                        cursor={{fill: '#1e293b'}} 
                        content={({ active, payload, label }) => {
                          if (active && payload && payload.length) {
                            const val = payload[0].value as number;
                            const isAnomalous = val > 0.15;
                            return (
                              <div className="bg-slate-900 border border-slate-700 p-2 rounded shadow-lg text-xs z-50">
                                <p className="font-bold text-slate-200 mb-1">{label}</p>
                                <p className="text-slate-400">Deviation Score: <span className={isAnomalous ? "text-red-400 font-bold" : "text-emerald-400 font-bold"}>{val.toFixed(3)}</span></p>
                                <p className="text-[10px] text-slate-500 mt-1">{isAnomalous ? "Severe baseline drift detected." : "Normal operational variance."}</p>
                              </div>
                            );
                          }
                          return null;
                        }} 
                      />
                      <Bar dataKey="val" radius={[0, 4, 4, 0]} barSize={10}>
                        {
                          Object.entries(alert.shap_values).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={(entry[1] as number) > 0.15 ? "#ef4444" : "#10b981"} />
                          ))
                        }
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

          </div>
        )}

      </div>
    </div>
  );
}
