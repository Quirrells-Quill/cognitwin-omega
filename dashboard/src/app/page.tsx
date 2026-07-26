"use client";

import { useEffect, useState, useRef } from "react";
import LiveAlertFeed from "../components/LiveAlertFeed";
import IdentityInspector from "../components/IdentityInspector";
import SimulateAttackPanel from "../components/SimulateAttackPanel";
import ConceptDriftPanel from "../components/ConceptDriftPanel";
import KPIHeader from "../components/KPIHeader";
import ExecutiveSummary from "../components/ExecutiveSummary";
import LocationWidget from "@/components/LocationWidget";
import { Alert } from "../types";
import { Terminal, Lightbulb } from "lucide-react";
import Link from "next/link";

export default function DashboardPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [showSimulate, setShowSimulate] = useState(false);
  const [sequenceData, setSequenceData] = useState<any[] | null>(null);
  
  const wsRef = useRef<WebSocket | null>(null);
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    fetch(`${API_URL}/alerts/recent?limit=100`)
      .then(res => res.json())
      .then(data => {
        setAlerts(prev => {
          const rawAlerts = Array.isArray(data) ? data : (data.alerts || []);
          const fetchedAlerts = rawAlerts.map((raw: any) => ({
            id: raw.alert_id,
            timestamp: raw.timestamp,
            source_node_id: raw.source_node_id || "user_01",
            target_node_id: raw.target_node_id || "server_prod_01",
            attack_type: raw.attack_type,
            gate_decision: raw.gate_decision,
            confidence: raw.y_hat,
            S1: raw.S1,
            S2: raw.S2,
            physics_report: raw.physics_report,
            shap_values: raw.shap_groups,
            is_overridden: raw.overridden,
            location_name: raw.physics_report?.env_detail?.includes("geo jump") 
              ? `VPN Node (${raw.physics_report.env_detail.match(/\d+/)?.[0] || 'Unknown'} km)`
              : "US-East (Ashburn)",
          }));
          
          const combined = [...fetchedAlerts, ...prev];
          const map = new Map();
          combined.forEach(a => map.set(a.id, a));
          
          const uniqueAlerts = Array.from(map.values());
          uniqueAlerts.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
          return uniqueAlerts.slice(0, 100);
        });
      })
      .catch(err => console.error("Failed to load initial alerts", err));

    const wsUrl = API_URL.replace(/^http/, "ws") + "/ws/live";
    const connectWs = () => {
      const ws = new WebSocket(wsUrl);
      ws.onopen = () => console.log("Connected to live feed");
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "new_alert") {
            const raw = msg.data;
            const newAlert: Alert = {
              id: raw.alert_id,
              timestamp: raw.timestamp,
              source_node_id: raw.source_node_id || "user_01",
              target_node_id: raw.target_node_id || "server_prod_01",
              attack_type: raw.attack_type,
              gate_decision: raw.gate_decision,
              confidence: raw.y_hat,
              S1: raw.S1,
              S2: raw.S2,
              physics_report: raw.physics_report,
              shap_values: raw.shap_groups,
              is_overridden: raw.overridden,
              location_name: raw.physics_report?.env_detail?.includes("geo jump") 
                ? `VPN Node (${raw.physics_report.env_detail.match(/\d+/)?.[0] || 'Unknown'} km)`
                : "US-East (Ashburn)",
            };
            
            setAlerts(prev => {
              const idSet = new Set(prev.map(a => a.id));
              if (idSet.has(newAlert.id)) return prev;
              
              const updated = [newAlert, ...prev].slice(0, 100);
              updated.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
              return updated;
            });
            
            // If it has sequence results (from Concept Drift or Insider Drift injections), update the chart
            if (raw.sequence_results) {
              const formattedData = raw.sequence_results.map((r: any, idx: number) => ({
                eventNum: idx + 1,
                S2: r.S2,
                acm_mu_freq: r.acm_mu_freq,
                acm_mu_time: r.acm_mu_time,
              }));
              setSequenceData(formattedData);
            }
          } else if (msg.type === "alert_overridden") {
            setAlerts((prev) =>
              prev.map((a) => (a.id === msg.data.alert_id ? { ...a, is_overridden: true } : a))
            );
            setSelectedAlert((prev) =>
              prev?.id === msg.data.alert_id ? { ...prev, is_overridden: true } as Alert : prev
            );
          }
        } catch (e) {
          console.error("Failed to parse alert", e);
        }
      };
      ws.onclose = () => {
        console.log("Disconnected from live feed, reconnecting in 2s...");
        setTimeout(connectWs, 2000);
      };
      wsRef.current = ws;
    };

    connectWs();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [API_URL]);

  const handleInject = async (attackType: string) => {
    try {
      const response = await fetch(`${API_URL}/demo/inject`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          attack_type: attackType
        }),
      });
      if (!response.ok) {
        console.error("Injection failed", await response.text());
        return null;
      }
      return await response.json();
    } catch (e) {
      console.error("Network error on injection", e);
      return null;
    }
  };

  const handleOverride = async (alertId: number) => {
    try {
      const response = await fetch(`${API_URL}/demo/override`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ alert_id: alertId, note: "Manager override via UI" })
      });
      if (response.ok) {
        setAlerts((prev) =>
          prev.map((a) => (a.id === alertId ? { ...a, is_overridden: true } : a))
        );
        if (selectedAlert?.id === alertId) {
          setSelectedAlert({ ...selectedAlert, is_overridden: true } as Alert);
        }
      } else {
        console.error("Override failed", await response.text());
      }
    } catch (e) {
      console.error("Network error on override", e);
    }
  };

  const handleNodeClick = (nodeId: string) => {
    // If a node is clicked, simulate an alert selection for the inspector
    // We mock a minimal alert to trigger the inspector if we don't have a real alert
    const matchingAlert = alerts.find(a => a.source_node_id === nodeId) || {
      id: 0,
      timestamp: new Date().toISOString(),
      source_node_id: nodeId,
      target_node_id: "N/A",
      gate_decision: "ALLOW",
      confidence: 0,
      physics_report: {},
      shap_values: {},
      is_overridden: false
    };
    setSelectedAlert(matchingAlert as Alert);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-300 flex flex-col font-sans overflow-x-hidden">
      
      {/* GLOBAL HEADER */}
      <header className="flex justify-between items-center px-6 py-3 bg-slate-950 border-b border-slate-800">
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-black tracking-tighter uppercase text-white flex items-center gap-2">
            <span className="text-blue-500">CogniTwin</span>
            <span className="text-indigo-500">Omega</span>
          </h1>
          <div className="h-4 w-px bg-slate-700"></div>
          <span className="text-xs font-mono text-slate-500 uppercase tracking-widest">SOC Operations Center</span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/physics" className="flex items-center gap-2 px-3 py-1.5 bg-purple-900/20 border border-purple-800 hover:bg-purple-900/40 rounded text-xs font-bold uppercase tracking-wider text-purple-400 transition-colors">
            View 3D Physics
          </Link>
          <Link href="/architecture" className="flex items-center gap-2 px-3 py-1.5 bg-blue-900/20 border border-blue-800 hover:bg-blue-900/40 rounded text-xs font-bold uppercase tracking-wider text-blue-400 transition-colors">
            <Lightbulb size={14} /> ML Architecture
          </Link>
          <button 
            onClick={() => setShowSimulate(!showSimulate)}
            className="flex items-center gap-2 px-3 py-1.5 bg-slate-900 border border-slate-700 hover:bg-slate-800 rounded text-xs font-bold uppercase tracking-wider text-slate-300 transition-colors"
          >
            <Terminal size={14} /> Inject Demo Attack
          </button>
        </div>
      </header>

      {/* EXECUTIVE SUMMARY & KPI STRIP */}
      <div className="flex flex-col">
        <ExecutiveSummary />
        <KPIHeader />
      </div>

      {/* MAIN CONTENT PANE */}
      <main className="flex-1 flex flex-col relative p-4 bg-slate-950 min-h-[500px]">
        
        <div className="flex-1 flex flex-col gap-4">
          {showSimulate && (
            <div className="w-full max-w-4xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-4">
              <SimulateAttackPanel onInject={handleInject} />
              <ConceptDriftPanel onInject={handleInject} sequenceData={sequenceData} />
            </div>
          )}
          <div className="flex gap-4 flex-1">
            <div className="w-1/3 flex flex-col gap-4">
              <LocationWidget alerts={alerts} />
            </div>
            <div className="flex-1 flex flex-col">
               <LiveAlertFeed
                  alerts={alerts}
                  selectedAlert={selectedAlert}
                  onSelectAlert={setSelectedAlert}
                />
            </div>
          </div>
        </div>

        {/* IDENTITY INSPECTOR DRAWER */}
        <div className={`absolute top-0 right-0 h-full w-[400px] bg-slate-900 shadow-[-10px_0_30px_rgba(0,0,0,0.5)] transform transition-transform duration-300 ease-in-out z-50 ${selectedAlert ? "translate-x-0" : "translate-x-full"}`}>
          <IdentityInspector 
            alert={selectedAlert} 
            onOverride={handleOverride} 
            onClose={() => setSelectedAlert(null)} 
          />
        </div>

      </main>
    </div>
  );
}
