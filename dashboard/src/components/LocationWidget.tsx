"use client";

import { Alert } from "../types";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { useMemo } from "react";
import { MapPin } from "lucide-react";

interface LocationWidgetProps {
  alerts: Alert[];
}

export default function LocationWidget({ alerts }: LocationWidgetProps) {
  const data = useMemo(() => {
    const counts: Record<string, number> = {};
    alerts.forEach(a => {
      const loc = a.location_name || "Unknown";
      counts[loc] = (counts[loc] || 0) + 1;
    });
    
    return Object.entries(counts).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
  }, [alerts]);

  const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#ef4444'];
  
  // Highlight VPNs or odd locations dynamically for demo purposes
  const getColor = (entry: any, index: number) => {
    const n = entry.name.toLowerCase();
    if (n.includes("vpn") || n.includes("tor") || n.includes("proxy") || n.includes("london") || n.includes("moscow") || n.includes("beijing") || n.includes("pyongyang") || n.includes("tehran") || n.includes("hanoi") || n.includes("petersburg") || n.includes("shenzhen") || n.includes("lagos") || n.includes("bucharest") || n.includes("unknown device") || n.includes("unrecognized os") || n.includes("kuala lumpur") || n.includes("spoofed")) {
      return "#ef4444"; // Red for attacks
    }
    return COLORS[index % COLORS.length];
  };

  return (
    <div className="bg-slate-900 border border-slate-700 rounded-lg p-4 flex flex-col h-64">
      <div className="flex items-center gap-2 mb-2">
        <MapPin className="text-slate-400" size={16} />
        <h3 className="text-xs font-bold text-slate-400 tracking-wider uppercase">Active Geo-Locations (Last 50 Events)</h3>
      </div>
      
      <div className="flex-1 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-slate-500 text-xs italic">
            Waiting for telemetry...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={2}
                dataKey="value"
                stroke="none"
              >
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={getColor(entry, index)} />
                ))}
              </Pie>
              <Tooltip 
                contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #1e293b", fontSize: '12px', color: '#f1f5f9' }}
                itemStyle={{ color: '#f1f5f9' }}
              />
              <Legend 
                verticalAlign="middle" 
                align="right" 
                layout="vertical"
                iconType="circle"
                wrapperStyle={{ fontSize: '10px', color: '#94a3b8' }}
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
