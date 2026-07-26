"use client";

import { Alert } from "../types";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Legend } from "recharts";
import { AlertTriangle, ShieldCheck, HelpCircle } from "lucide-react";
import { useState, useEffect } from "react";

interface PhysicsReportPanelProps {
  alert: Alert | null;
  onOverride: (id: number) => void;
}

export default function PhysicsReportPanel({ alert, onOverride }: PhysicsReportPanelProps) {
  const [isOverriding, setIsOverriding] = useState(false);
  const [twinData, setTwinData] = useState<any>(null);

  useEffect(() => {
    if (alert?.source_node_id) {
      fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/twin/${alert.source_node_id}?alert_id=${alert.id}`)
        .then(res => res.json())
        .then(data => setTwinData(data))
        .catch(err => console.error("Failed to fetch twin data", err));
    }
  }, [alert]);

  if (!alert) {
    return (
      <div className="flex flex-col h-full bg-slate-900 border border-slate-700 rounded-xl items-center justify-center text-slate-500">
        <ShieldCheck className="w-16 h-16 mb-4 opacity-20" />
        <p>Select an alert to view its Physics Report</p>
      </div>
    );
  }

  const handleOverride = async () => {
    setIsOverriding(true);
    await onOverride(alert.id);
    setIsOverriding(false);
  };

  const shapData = [
    { name: "GNN (Struct)", value: alert.shap_values.v_gnn },
    { name: "COI", value: alert.shap_values.v_coi },
    { name: "Cognitive", value: alert.shap_values.v_cog },
    { name: "Twin Dev", value: alert.shap_values.v_twindev },
    { name: "Context", value: alert.shap_values.v_ctx },
    { name: "Env", value: alert.shap_values.v_env },
  ];

  const getConfidenceColor = (decision: string) => {
    switch (decision) {
      case "AUTO_BLOCK": return "text-status-block";
      case "ABSTAIN_ESCALATE": return "text-status-escalate";
      default: return "text-status-allow";
    }
  };

  const radarData = twinData ? [
    { subject: "Baseline Dist", A: twinData.baseline.baseline_distance, B: twinData.current_session.baseline_distance },
    { subject: "Cosine Sim", A: twinData.baseline.cosine_similarity, B: twinData.current_session.cosine_similarity },
    { subject: "Peer Div", A: twinData.baseline.peer_divergence, B: twinData.current_session.peer_divergence },
    { subject: "Failure Rate", A: twinData.baseline.failure_rate, B: twinData.current_session.failure_rate },
  ] : [];

  const radarColor = alert.gate_decision === "AUTO_BLOCK" ? "#ef4444" : alert.gate_decision === "ABSTAIN_ESCALATE" ? "#eab308" : "#22c55e";

  return (
    <div className="flex flex-col h-full bg-slate-900 border border-slate-700 rounded-xl overflow-hidden shadow-xl">
      <div className="p-4 border-b border-slate-700 bg-slate-800 flex justify-between items-center">
        <h2 className="text-lg font-semibold tracking-wide text-slate-100 flex items-center gap-2">
          Physics Report Analysis
        </h2>
        {alert.gate_decision !== "ALLOW" && !alert.is_overridden && (
          <button
            onClick={handleOverride}
            disabled={isOverriding}
            className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 active:bg-blue-700 text-white text-xs font-semibold rounded-md shadow transition-colors disabled:opacity-50"
          >
            {isOverriding ? "Overriding..." : "Break Glass Override"}
          </button>
        )}
        {alert.is_overridden && (
          <span className="px-3 py-1 border border-blue-500 text-blue-400 bg-blue-500/10 text-xs font-bold rounded-md">
            OVERRIDDEN
          </span>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        <div className="grid grid-cols-2 gap-6 mb-8">
          <div className="bg-slate-800/50 p-4 rounded-lg border border-slate-700">
            <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">Gate Decision</div>
            <div className={`text-2xl font-bold ${getConfidenceColor(alert.gate_decision)}`}>
              {alert.gate_decision}
            </div>
          </div>
          <div className="bg-slate-800/50 p-4 rounded-lg border border-slate-700">
            <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">Model Confidence</div>
            <div className="text-2xl font-bold text-slate-100">
              {(alert.confidence * 100).toFixed(1)}%
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div>
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 border-b border-slate-700 pb-2">
              Feature Attribution (SHAP)
            </h3>
            <div className="h-48 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={shapData} layout="vertical" margin={{ top: 0, right: 0, left: 30, bottom: 0 }}>
                  <XAxis type="number" hide />
                  <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: "#94a3b8", fontSize: 12 }} />
                  <Tooltip
                    cursor={{ fill: "rgba(255,255,255,0.05)" }}
                    contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px" }}
                    itemStyle={{ color: "#e2e8f0" }}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                    {shapData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.value > 0 ? "#ef4444" : "#22c55e"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 border-b border-slate-700 pb-2">
              Digital Twin View
            </h3>
            <div className="h-48 w-full">
              {twinData ? (
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="70%" data={radarData}>
                    <PolarGrid stroke="#334155" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 1]} tick={false} axisLine={false} />
                    <Radar name="Baseline" dataKey="A" stroke="#64748b" fill="#64748b" fillOpacity={0.1} strokeDasharray="3 3" />
                    <Radar name="Current Session" dataKey="B" stroke={radarColor} fill={radarColor} fillOpacity={0.4} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px" }}
                      itemStyle={{ color: "#e2e8f0" }}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 10 }} />
                  </RadarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-slate-500 text-xs">
                  Loading Twin Profile...
                </div>
              )}
            </div>
          </div>
        </div>

        <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 border-b border-slate-700 pb-2">
          Human-Readable Explanations
        </h3>
        <div className="space-y-3">
          {Object.entries(alert.physics_report).map(([key, value]) => {
            if (!value) return null;
            const text = typeof value === "object" ? (value as any).detail : String(value);
            return (
              <div key={key} className="flex items-start gap-3 bg-slate-800/30 p-3 rounded-md border border-slate-700/50">
                <AlertTriangle className="w-5 h-5 text-status-escalate mt-0.5 flex-shrink-0" />
                <div>
                  <div className="text-xs font-mono text-slate-400 mb-0.5">{key.replace(/_/g, " ").toUpperCase()}</div>
                  <div className="text-sm text-slate-200">{text}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
