"use client";

import { Alert } from "../types";
import { ArrowRight, Activity, Filter, Search } from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, Cell } from "recharts";
import { useState } from "react";

interface LiveAlertFeedProps {
  alerts: Alert[];
  selectedAlert: Alert | null;
  onSelectAlert: (alert: Alert) => void;
}

export default function LiveAlertFeed({ alerts, selectedAlert, onSelectAlert }: LiveAlertFeedProps) {
  const [filter, setFilter] = useState<string>("ALL");
  const [search, setSearch] = useState("");
  const [sortMode, setSortMode] = useState<"TIME" | "RISK">("TIME");

  const filteredAlerts = alerts.filter(a => {
    if (filter !== "ALL" && a.gate_decision !== filter) return false;
    if (search) {
      const s = search.toLowerCase();
      if (
        !(a.source_node_id && String(a.source_node_id).toLowerCase().includes(s)) &&
        !(a.target_node_id && String(a.target_node_id).toLowerCase().includes(s)) &&
        !(a.attack_type && String(a.attack_type).toLowerCase().includes(s))
      ) {
        return false;
      }
    }
    return true;
  });

  if (sortMode === "RISK") {
    filteredAlerts.sort((a, b) => (b.confidence || 0) - (a.confidence || 0));
  } else {
    // Default time sort (assuming already sorted descending by backend/frontend insertion)
    // If not, we could explicitly sort by timestamp here, but array index order is fine for stream
  }

  return (
    <div className="flex flex-col h-full max-h-[600px] bg-slate-950 border border-slate-800 shadow-xl overflow-hidden rounded-xl">
      
      {/* Header & Controls */}
      <div className="p-3 border-b border-slate-800 bg-slate-900/50 flex flex-col gap-3">
        <div className="flex justify-between items-center">
          <h2 className="text-sm font-bold tracking-widest text-slate-200 uppercase flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
            Live Event Stream
          </h2>
          <div className="text-[10px] text-slate-500 font-mono flex items-center gap-2">
            <Activity size={12} className="text-slate-400" />
            0.1 EVT/SEC
          </div>
        </div>
        
        <div className="flex gap-2 items-center">
          <div className="relative flex-1">
            <Search size={12} className="absolute left-2 top-2 text-slate-500" />
            <input 
              type="text" 
              placeholder="Search identities or assets..." 
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded py-1 pl-6 pr-2 text-xs text-slate-300 focus:outline-none focus:border-slate-600"
            />
          </div>
          <div className="flex bg-slate-950 rounded border border-slate-800 overflow-hidden text-[10px] font-bold mr-2">
            <button onClick={() => setSortMode("TIME")} className={`px-2 py-1 ${sortMode === "TIME" ? "bg-slate-700 text-white" : "text-slate-500 hover:text-slate-300"}`}>TIME</button>
            <button onClick={() => setSortMode("RISK")} className={`px-2 py-1 ${sortMode === "RISK" ? "bg-red-900/50 text-red-400" : "text-slate-500 hover:text-slate-300"}`}>RISK</button>
          </div>

          <div className="flex bg-slate-950 rounded border border-slate-800 overflow-hidden text-[10px] font-bold">
            <button onClick={() => setFilter("ALL")} className={`px-2 py-1 ${filter === "ALL" ? "bg-slate-700 text-white" : "text-slate-500 hover:text-slate-300"}`}>ALL</button>
            <button onClick={() => setFilter("AUTO_BLOCK")} className={`px-2 py-1 ${filter === "AUTO_BLOCK" ? "bg-red-900/50 text-red-400" : "text-slate-500 hover:text-slate-300"}`}>CRIT</button>
            <button onClick={() => setFilter("ABSTAIN_ESCALATE")} className={`px-2 py-1 ${filter === "ABSTAIN_ESCALATE" ? "bg-amber-900/50 text-amber-400" : "text-slate-500 hover:text-slate-300"}`}>WARN</button>
          </div>
        </div>
      </div>

      {/* Dense Table View */}
      <div className="flex-1 overflow-y-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead className="sticky top-0 bg-slate-950/90 backdrop-blur border-b border-slate-800 z-10 text-[10px] uppercase text-slate-500 tracking-wider">
            <tr>
              <th className="py-2 px-3 font-semibold w-20">Time</th>
              <th className="py-2 px-3 font-semibold">Path (Sub &rarr; Obj)</th>
              <th className="py-2 px-3 font-semibold text-center w-16">Status</th>
              <th className="py-2 px-3 font-semibold text-center w-16">S1/S2</th>
              <th className="py-2 px-3 font-semibold">Context / Reason</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {filteredAlerts.length === 0 ? (
              <tr>
                <td colSpan={5} className="py-10 text-center text-slate-600">No events matching criteria.</td>
              </tr>
            ) : (
              filteredAlerts.map((alert) => {
                const isSelected = selectedAlert?.id === alert.id;
                
                // Determine row background color mapping
                let rowBg = isSelected ? "bg-slate-800" : "hover:bg-slate-900/50";
                let statusBg = "bg-emerald-500/10 text-emerald-400 border-emerald-500/20";
                let statusText = "NORM";
                
                if (alert.gate_decision === "AUTO_BLOCK") {
                  statusBg = "bg-red-500/10 text-red-400 border-red-500/20";
                  statusText = "CRIT";
                  if (isSelected) rowBg = "bg-red-950/30";
                } else if (alert.gate_decision === "ABSTAIN_ESCALATE") {
                  statusBg = "bg-amber-500/10 text-amber-400 border-amber-500/20";
                  statusText = "WARN";
                  if (isSelected) rowBg = "bg-amber-950/30";
                }

                // Sparkline data
                const sData = [
                  { name: "S1", val: alert.S1 || 0.5 },
                  { name: "S2", val: alert.S2 || 0.5 }
                ];

                return (
                  <tr 
                    key={alert.id} 
                    onClick={() => onSelectAlert(alert)}
                    className={`${rowBg} cursor-pointer transition-colors group`}
                  >
                    <td className="py-2 px-3 text-[10px] text-slate-400 font-mono whitespace-nowrap">
                      {new Date(alert.timestamp).toLocaleTimeString([], { hour12: false, hour: '2-digit', minute:'2-digit', second:'2-digit' })}
                    </td>
                    
                    <td className="py-2 px-3 whitespace-nowrap">
                      <div className="flex items-center gap-1.5 font-mono text-[10px]">
                        <span className="text-slate-300 group-hover:text-white transition-colors">{alert.source_node_id}</span>
                        <ArrowRight size={10} className="text-slate-600" />
                        <span className="text-slate-300 group-hover:text-white transition-colors">{alert.target_node_id}</span>
                      </div>
                    </td>

                    <td className="py-2 px-3 text-center">
                      <span className={`inline-block px-1.5 py-0.5 text-[9px] font-bold border rounded-sm ${statusBg}`}>
                        {statusText}
                      </span>
                    </td>

                    <td className="py-2 px-3">
                      <div className="w-12 h-4 mx-auto">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={sData}>
                            <Bar dataKey="val" radius={[1, 1, 0, 0]}>
                              {sData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={entry.val > 0.7 ? "#ef4444" : "#10b981"} />
                              ))}
                            </Bar>
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </td>

                    <td className="py-2 px-3 text-[10px] truncate max-w-[250px] flex items-center justify-between">
                      <div className="flex flex-col">
                        <div className="flex items-center">
                          {alert.attack_type && alert.attack_type !== "NORMAL" ? (
                            <span className={alert.gate_decision === "ALLOW" ? "text-emerald-400 font-bold uppercase" : "text-red-400 font-bold uppercase"}>
                              {alert.attack_type === "BRUTE_FORCE" ? "12 failed auths in 45s from single source" : 
                               alert.attack_type === "CREDENTIAL_STUFFING" ? "Cross-entity failure spike, 4 IDs from 1 IP" : 
                               alert.attack_type === "DEVICE_SPOOFING" ? "Novel unauthorized fingerprint detected" : 
                               alert.attack_type === "INSIDER_DRIFT" ? "Legitimate footprint expansion" :
                               alert.attack_type === "CONCEPT_DRIFT" ? "Role change / baseline adaptation" :
                               alert.attack_type.replace(/_/g, " ")}
                            </span>
                          ) : alert.gate_decision === "ALLOW" ? (
                            <span className="text-emerald-500/70">Routine expected access profile</span>
                          ) : (
                            <span className="text-amber-400">
                              Anomaly: High {
                                Object.entries(alert.shap_values || {})
                                  .sort((a, b) => (b[1] as number) - (a[1] as number))[0]?.[0].replace("v_", "").toUpperCase() || "UNKNOWN"
                              } Variance
                            </span>
                          )}
                        </div>
                        
                        {/* Information Heavy Context for CISO view */}
                        <div className="flex items-center gap-2 text-[9px] text-slate-500 mt-1 font-mono">
                           <span>IP: 192.168.{((parseInt(alert.source_node_id.replace(/\D/g,'')) || 1) % 255)}.{alert.id % 255}</span>
                           <span>•</span>
                           <span>Geo: {alert.location_name || "US-East (Ashburn)"}</span>
                           <span>•</span>
                           <span>History: {alerts.filter(a => a.source_node_id === alert.source_node_id && a.id <= alert.id).length} prior</span>
                           {alert.gate_decision !== "ALLOW" && (
                             <>
                               <span>•</span>
                               <span>Target: {alert.target_node_id}</span>
                             </>
                           )}
                        </div>
                      </div>
                      {alert.gate_decision === "AUTO_BLOCK" && (
                         <button 
                           onClick={(e) => { 
                             e.stopPropagation(); 
                             fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/demo/resolve`, { 
                               method: "POST", 
                               headers: { "Content-Type": "application/json" }, 
                               body: JSON.stringify({ alert_id: alert.id }) 
                             }); 
                           }}
                           className="ml-2 px-2 py-1 bg-slate-800 hover:bg-slate-700 text-white rounded text-[9px] font-bold uppercase tracking-widest border border-slate-600 transition-colors"
                         >
                           Resolve
                         </button>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
