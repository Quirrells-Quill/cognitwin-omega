"use client";

import { useState } from "react";
import { ShieldAlert, Fingerprint, Map, Zap, Key, Lock, Users, Smartphone, TrendingUp, Activity } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer } from "recharts";

interface SimulateAttackPanelProps {
  onInject: (attackType: string) => Promise<any>;
}

export default function SimulateAttackPanel({ onInject }: SimulateAttackPanelProps) {
  const [loading, setLoading] = useState<string | null>(null);
  const [sequenceData, setSequenceData] = useState<any[] | null>(null);

  const attacks = [
    {
      id: "credential_misuse",
      name: "Credential Misuse",
      icon: <Fingerprint className="w-5 h-5 mb-2" />,
      desc: "Foreign device fingerprint",
    },
    {
      id: "impossible_travel",
      name: "Impossible Travel",
      icon: <Map className="w-5 h-5 mb-2" />,
      desc: "8500 km jump in seconds",
    },
    {
      id: "machine_speed",
      name: "Machine-Speed Movement",
      icon: <Zap className="w-5 h-5 mb-2" />,
      desc: "Zero typing variance, <5ms UI delta",
    },
    {
      id: "privilege_escalation",
      name: "Privilege Escalation",
      icon: <Key className="w-5 h-5 mb-2" />,
      desc: "HR role probing core DB",
    },
    {
      id: "brute_force",
      name: "Brute Force",
      icon: <Lock className="w-5 h-5 mb-2" />,
      desc: "Rapid failed auth from one source",
    },
    {
      id: "credential_stuffing",
      name: "Credential Stuffing",
      icon: <Users className="w-5 h-5 mb-2" />,
      desc: "Failed auth across many users",
    },
    {
      id: "device_spoofing",
      name: "Device Spoofing",
      icon: <Smartphone className="w-5 h-5 mb-2" />,
      desc: "Novel fingerprint spoofing",
    },
    {
      id: "ddos_lockout",
      name: "DDoS System Lockout",
      icon: <ShieldAlert className="w-5 h-5 mb-2 text-red-500" />,
      desc: "Volumetric flood. Break Glass override required.",
    },
    {
      id: "insider_drift",
      name: "Legitimate Role Growth",
      icon: <TrendingUp className="w-5 h-5 mb-2 text-emerald-500" />,
      desc: "Gradual footprint expansion (False-Positive test)",
      isLegitimate: true,
    },
    {
      id: "concept_drift",
      name: "Concept Drift Adaptation",
      icon: <Activity className="w-5 h-5 mb-2 text-blue-500" />,
      desc: "Simulate role change to show ACM adaptation",
      isLegitimate: true,
      isDrift: true,
    },
  ];

  const handleInject = async (id: string) => {
    setLoading(id);
    setSequenceData(null);
    const result = await onInject(id);
    if (id === "concept_drift" && result?.sequence_results) {
      // Map sequence results to chart data
      const chartData = result.sequence_results.map((r: any, idx: number) => ({
        eventNum: idx + 1,
        S2: r.S2,
        acm_mu_freq: r.acm_mu_freq,
        acm_mu_time: r.acm_mu_time,
      }));
      setSequenceData(chartData);
    }
    setLoading(null);
  };

  return (
    <div className="bg-slate-900 border border-slate-700 rounded-xl overflow-hidden shadow-xl">
      <div className="p-4 border-b border-slate-700 bg-slate-800">
        <h2 className="text-lg font-semibold tracking-wide text-slate-100 flex items-center gap-2">
          <ShieldAlert className="text-red-500 w-5 h-5" />
          Simulate Attack
        </h2>
        <p className="text-xs text-slate-400 mt-1">Inject synthetic attack vectors live</p>
      </div>
      <div className="p-4 grid grid-cols-2 gap-4">
        {attacks.filter(a => a.id !== "concept_drift").map((attack) => (
          <button
            key={attack.id}
            onClick={() => handleInject(attack.id)}
            disabled={loading !== null}
            className={`flex flex-col items-center justify-center p-4 rounded-lg border transition-all text-center ${
              loading === attack.id
                ? (attack.isLegitimate ? "bg-emerald-900/40 border-emerald-500 text-emerald-400 opacity-70" : "bg-red-900/40 border-red-500 text-red-400 opacity-70")
                : (attack.isLegitimate ? "bg-slate-800 border-slate-600 hover:border-emerald-500 hover:bg-slate-700 hover:text-emerald-400 text-slate-300" : "bg-slate-800 border-slate-600 hover:border-red-500 hover:bg-slate-700 hover:text-red-400 text-slate-300")
            }`}
          >
            {attack.icon}
            <span className="text-sm font-bold">{attack.name}</span>
            <span className="text-[10px] text-slate-400 mt-1">{attack.desc}</span>
            {loading === attack.id && <span className="text-xs mt-2 animate-pulse">Injecting...</span>}
          </button>
        ))}
      </div>
    </div>
  );
}
