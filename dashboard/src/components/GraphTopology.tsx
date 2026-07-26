"use client";

import { useEffect, useState, useRef } from "react";
import cytoscape from "cytoscape";

interface GraphTopologyProps {
  onNodeClick?: (nodeId: string) => void;
}

export default function GraphTopology({ onNodeClick }: GraphTopologyProps) {
  const [elements, setElements] = useState<any[]>([]);
  const [pathOverlays, setPathOverlays] = useState<any>({});
  const [selectedSubject, setSelectedSubject] = useState<string | null>(null);
  const [colorBy, setColorBy] = useState<"hr_role_cluster" | "coi_cluster_id">("hr_role_cluster");
  const cyRef = useRef<cytoscape.Core | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  // Fetch initial graph snapshot
  useEffect(() => {
    fetch(`${API_URL}/graph/snapshot`)
      .then(res => res.json())
      .then(data => {
        setElements([...data.nodes, ...data.edges]);
      })
      .catch(err => console.error("Failed to fetch graph snapshot", err));
  }, [API_URL]);

  // Subscribe to live events for animation
  useEffect(() => {
    const wsUrl = API_URL.replace(/^http/, "ws") + "/ws/live";
    const connectWs = () => {
      const ws = new WebSocket(wsUrl);
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "new_alert" && cyRef.current) {
            const raw = msg.data;
            const src = raw.source_node_id || "user_01";
            const tgt = raw.target_node_id || "server_prod_01";
            const isAnomaly = raw.gate_decision === "AUTO_BLOCK" || raw.gate_decision === "ABSTAIN_ESCALATE";
            
            const cy = cyRef.current;
            const edge = cy.edges(`[source = "${src}"][target = "${tgt}"]`);
            
            if (edge.length > 0) {
              const originalWidth = edge.style("width");
              const originalColor = edge.style("line-color");
              
              if (isAnomaly) {
                edge.style({ "line-color": "#ef4444", "width": 6 });
                setTimeout(() => {
                  edge.style({ "line-color": originalColor, "width": originalWidth });
                }, 2000);
              } else {
                edge.style({ "line-color": "#10b981", "width": 4 });
                setTimeout(() => {
                  edge.style({ "line-color": originalColor, "width": originalWidth });
                }, 500);
              }
            }
            
            // If the alert belongs to our selected subject, refresh their path
            if (selectedSubject && src === selectedSubject) {
              window.dispatchEvent(new CustomEvent("refreshPaths", { detail: selectedSubject }));
            }
          }
        } catch (e) {
          console.error("WebSocket message error", e);
        }
      };
      ws.onclose = () => setTimeout(connectWs, 2000);
      wsRef.current = ws;
    };

    connectWs();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [API_URL, selectedSubject]);

  // Fetch path overlays for selected subject
  useEffect(() => {
    if (!selectedSubject) return;
    
    const fetchPaths = async () => {
      try {
        const res = await fetch(`${API_URL}/graph/subject/${selectedSubject}/paths`);
        const data = await res.json();
        
        const expectedEdges = data.expected_path.map((target: any, idx: number) => ({
          data: {
            id: `ghost-${selectedSubject}-${target.target_id}-${idx}`,
            source: selectedSubject,
            target: target.target_id,
            probability: target.probability,
            type: "expected",
          },
          style: {
            "line-color": "#888888",
            "line-style": "dashed",
            "opacity": Math.max(0.3, target.probability * 0.8),
            "width": 1.5,
            "z-index": 0,
          },
        }));
        
        const actualEdges = data.actual_path.map((target: any, idx: number) => ({
          data: {
            id: `actual-${selectedSubject}-${target.target_id}-${idx}`,
            source: selectedSubject,
            target: target.target_id,
            gate_decision: target.gate_decision,
            type: "actual",
          },
          style: {
            "line-color": 
              target.gate_decision === "AUTO_BLOCK" ? "#ef4444" :
              target.gate_decision === "ABSTAIN_ESCALATE" ? "#f59e0b" : "#10b981",
            "line-style": "solid",
            "opacity": 1.0,
            "width": 2.5,
            "z-index": 10,
          },
        }));
        
        setPathOverlays({
          [selectedSubject]: {
            expected: expectedEdges,
            actual: actualEdges,
            divergence: data.divergence_detected,
          },
        });
      } catch (err) {
        console.error("Failed to fetch path prediction", err);
      }
    };
    
    fetchPaths();
    
    // Listen for custom event triggered by websocket
    const handleRefresh = (e: any) => {
      if (e.detail === selectedSubject) fetchPaths();
    };
    window.addEventListener("refreshPaths", handleRefresh);
    
    const interval = setInterval(fetchPaths, 5000);
    return () => {
      clearInterval(interval);
      window.removeEventListener("refreshPaths", handleRefresh);
    };
  }, [API_URL, selectedSubject]);

  // Combine elements
  const displayElements = [
    ...elements,
    ...(selectedSubject && pathOverlays[selectedSubject]
      ? [
          ...pathOverlays[selectedSubject].expected,
          ...pathOverlays[selectedSubject].actual,
        ]
      : []),
  ];

  // Handle color toggling and click events
  useEffect(() => {
    if (cyRef.current) {
      const cy = cyRef.current;
      
    }
  }, [colorBy, elements, onNodeClick]); // Re-attach click events if colorBy/elements change (wait, we will manage cy manually)

  // Initialize and update native Cytoscape instance
  useEffect(() => {
    if (!containerRef.current || displayElements.length === 0) return;

    if (!cyRef.current) {
      cyRef.current = cytoscape({
        container: containerRef.current,
        elements: displayElements,
        style: style,
        layout: layout,
        wheelSensitivity: 0.1
      });

      // Click Interaction
      cyRef.current.on('tap', 'node', (e) => {
        const nodeId = e.target.id();
        setSelectedSubject(nodeId);
        if (onNodeClick) onNodeClick(nodeId);
      });
      
      // Tap background to clear selection
      cyRef.current.on('tap', (e) => {
        if (e.target === cyRef.current) {
          setSelectedSubject(null);
        }
      });
      
      // Hover Interactions
      cyRef.current.on('mouseover', 'node', (e) => {
        const node = e.target;
        node.style('border-width', 2);
        node.style('border-color', '#fff');
      });
      cyRef.current.on('mouseout', 'node', (e) => {
        const node = e.target;
        node.style('border-width', 0);
      });

    } else {
      // Update elements incrementally to avoid n is not a function batch errors
      cyRef.current.json({ elements: displayElements });
      // Apply new layout
      cyRef.current.layout(layout).run();
    }
  }, [displayElements]); // Re-run when displayElements updates

  const zoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.2);
  const zoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.8);
  const fitGraph = () => cyRef.current?.fit();

  const layout = {
    name: "cose",
    idealEdgeLength: 100,
    nodeOverlap: 20,
    refresh: 20,
    fit: true,
    padding: 30,
    randomize: false,
    componentSpacing: 100,
    nodeRepulsion: 400000,
    edgeElasticity: 100,
    nestingFactor: 5,
    gravity: 80,
    numIter: 1000,
    initialTemp: 200,
    coolingFactor: 0.95,
    minTemp: 1.0
  };

  const style = [
    {
      selector: "node",
      style: {
        "label": "data(id)",
        "color": "#e2e8f0",
        "font-size": "10px",
        "text-valign": "bottom",
        "text-margin-y": 5,
        "width": "mapData(pagerank_mass, 0, 0.1, 15, 45)",
        "height": "mapData(pagerank_mass, 0, 0.1, 15, 45)",
        "background-color": "#94a3b8"
      }
    },
    {
      selector: "edge",
      style: {
        "width": 2,
        "line-color": "#475569",
        "target-arrow-color": "#475569",
        "target-arrow-shape": "triangle",
        "curve-style": "bezier",
        "opacity": 0.5
      }
    },
    {
      selector: "edge[type='expected']",
      style: {
        "line-color": "data(line-color)",
        "line-style": "dashed",
        "opacity": "data(opacity)",
        "width": "data(width)"
      }
    },
    {
      selector: "edge[type='actual']",
      style: {
        "line-color": "data(line-color)",
        "opacity": "data(opacity)",
        "width": "data(width)",
        "target-arrow-color": "data(line-color)"
      }
    }
  ] as cytoscape.Stylesheet[];

  return (
    <div className="relative w-full h-full bg-slate-950 rounded-xl overflow-hidden shadow-xl flex flex-col">
      <header className="absolute top-0 left-0 right-0 z-10 p-3 bg-gradient-to-b from-slate-950 to-transparent flex justify-between items-start pointer-events-none">
        <div>
          <h2 className="text-sm font-bold text-slate-200 pointer-events-auto">Active Topology</h2>
          <p className="text-[10px] text-slate-400 pointer-events-auto">{elements.length} components</p>
        </div>
        
        <div className="flex flex-col gap-2 pointer-events-auto">
          <div className="flex bg-slate-900 rounded-md border border-slate-700 overflow-hidden">
            <button 
              onClick={() => setColorBy("hr_role_cluster")}
              className={`px-3 py-1.5 text-[10px] font-semibold transition-colors ${colorBy === "hr_role_cluster" ? "bg-slate-700 text-white" : "text-slate-400 hover:text-slate-200"}`}
            >
              Role
            </button>
            <button 
              onClick={() => setColorBy("coi_cluster_id")}
              className={`px-3 py-1.5 text-[10px] font-semibold transition-colors ${colorBy === "coi_cluster_id" ? "bg-slate-700 text-white" : "text-slate-400 hover:text-slate-200"}`}
            >
              COI
            </button>
          </div>

          <div className="flex bg-slate-900 rounded-md border border-slate-700 overflow-hidden self-end">
            <button onClick={zoomIn} className="px-2 py-1 text-slate-400 hover:text-white hover:bg-slate-700">+</button>
            <button onClick={zoomOut} className="px-2 py-1 text-slate-400 hover:text-white hover:bg-slate-700">-</button>
            <button onClick={fitGraph} className="px-2 py-1 text-[10px] font-bold text-slate-400 hover:text-white hover:bg-slate-700">FIT</button>
          </div>
        </div>
      </header>

      {/* Fixed Legend */}
      <div className="absolute bottom-4 left-4 z-10 bg-slate-900/90 border border-slate-700 p-3 rounded-lg pointer-events-none">
        <h4 className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2">Legend</h4>
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-slate-500"></div>
            <span className="text-[10px] text-slate-300">Size = PageRank Mass</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-0.5 bg-red-500"></div>
            <span className="text-[10px] text-slate-300">Anomaly Pulse</span>
          </div>
          <div className="flex items-center gap-2 mt-2 pt-2 border-t border-slate-700/50">
            {colorBy === "hr_role_cluster" ? (
              <div className="grid grid-cols-2 gap-x-2 gap-y-1">
                <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#f472b6]"></div><span className="text-[9px] text-slate-400">HR</span></div>
                <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#38bdf8]"></div><span className="text-[9px] text-slate-400">DevOps</span></div>
                <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#4ade80]"></div><span className="text-[9px] text-slate-400">Server</span></div>
                <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#facc15]"></div><span className="text-[9px] text-slate-400">Sales</span></div>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-[#475569]"></div><span className="text-[9px] text-slate-400">Noise (-1)</span>
              </div>
            )}
          </div>
          <div className="mt-2 pt-2 border-t border-slate-700/50">
            <h4 className="text-[9px] font-bold text-slate-300 uppercase mb-1">Ghost Trails</h4>
            <div className="flex items-center gap-2">
              <div className="w-4 border-b-2 border-dashed border-gray-500"></div>
              <span className="text-[9px] text-slate-400">Expected Path</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 border-b-2 border-green-500"></div>
              <span className="text-[9px] text-slate-400">Actual (Allow)</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 border-b-2 border-red-500"></div>
              <span className="text-[9px] text-slate-400">Actual (Block)</span>
            </div>
          </div>
        </div>
      </div>

      {selectedSubject && pathOverlays[selectedSubject]?.divergence && (
        <div className="absolute top-16 left-1/2 transform -translate-x-1/2 z-20 bg-red-500/90 text-white px-4 py-2 rounded-full shadow-lg text-xs font-bold uppercase tracking-widest flex items-center gap-2 animate-pulse">
          <span className="text-sm">⚠</span> Divergence Detected
        </div>
      )}

      <div className="flex-1 w-full relative" ref={containerRef}>
        {!containerRef.current && (
          <div className="flex h-full items-center justify-center text-slate-600 text-sm animate-pulse">
            Constructing Spatio-Temporal Graph...
          </div>
        )}
      </div>
    </div>
  );
}
