"use client";

import { useState } from "react";
import { Activity, Play } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer } from "recharts";

interface ConceptDriftPanelProps {
  onInject: (attackType: string) => Promise<any>;
  sequenceData: any[] | null;
}

export default function ConceptDriftPanel({ onInject, sequenceData }: ConceptDriftPanelProps) {
  const [loading, setLoading] = useState(false);

  const handleInject = async () => {
    setLoading(true);
    await onInject("concept_drift");
    setLoading(false);
  };

  return (
    <div className="bg-slate-900 border border-blue-500/50 rounded-xl overflow-hidden shadow-[0_0_15px_rgba(59,130,246,0.2)]">
      <div className="p-4 border-b border-slate-700 bg-slate-800 flex justify-between items-center">
        <div>
          <h2 className="text-lg font-semibold tracking-wide text-blue-400 flex items-center gap-2">
            <Activity className="w-5 h-5" />
            Concept Drift Adaptation Demo
          </h2>
          <p className="text-xs text-slate-400 mt-1">Watch the ACM dynamically learn a new role pattern</p>
        </div>
        <button
          onClick={handleInject}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg transition-colors disabled:opacity-50"
        >
          {loading ? (
             <span className="animate-pulse flex items-center gap-2"><Activity className="w-4 h-4" /> Simulating...</span>
          ) : (
             <><Play className="w-4 h-4" /> Simulate Role Change</>
          )}
        </button>
      </div>

      <div className="p-4 bg-slate-800/50 min-h-[250px] flex flex-col justify-center">
        {!sequenceData || sequenceData.length === 0 ? (
          <div className="text-center text-slate-500">
            <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p className="text-sm">Click "Simulate Role Change" to begin the live demonstration.</p>
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sequenceData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="eventNum" stroke="#94a3b8" fontSize={12} label={{ value: 'Event Sequence', position: 'insideBottomRight', offset: -5, fill: '#94a3b8', fontSize: 10 }} />
                <YAxis yAxisId="left" stroke="#ef4444" fontSize={12} domain={[0, 1]} />
                <YAxis yAxisId="right" orientation="right" stroke="#3b82f6" fontSize={12} />
                <RechartsTooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} itemStyle={{ color: '#e2e8f0' }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line yAxisId="left" type="monotone" dataKey="S2" stroke="#ef4444" strokeWidth={3} name="Behavioral Score (S2)" dot={{ r: 4 }} isAnimationActive={false} />
                <Line yAxisId="right" type="monotone" dataKey="acm_mu_freq" stroke="#3b82f6" strokeWidth={2} strokeDasharray="5 5" name="ACM Target Freq" dot={false} isAnimationActive={false} />
                <Line yAxisId="right" type="monotone" dataKey="acm_mu_time" stroke="#8b5cf6" strokeWidth={2} strokeDasharray="5 5" name="ACM Target Time" dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
            <p className="text-xs text-slate-400 mt-3 text-center">
              The Behavioral Anomaly Score (red) initially spikes but decays as the Living ACM (blue/purple) updates its internal tolerance thresholds event-by-event.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
