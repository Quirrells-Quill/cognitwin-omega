"use client";

import Link from "next/link";
import { ArrowLeft, BrainCircuit, Network, Cpu, Shield, Users, Activity, BarChart, Database } from "lucide-react";

export default function ArchitecturePage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-300 font-sans p-6 overflow-y-auto">
      <div className="max-w-6xl mx-auto space-y-10">
        
        {/* Header */}
        <header className="flex flex-col gap-4">
          <Link href="/" className="inline-flex items-center gap-2 text-xs font-bold text-slate-500 hover:text-blue-400 uppercase tracking-widest transition-colors w-fit">
            <ArrowLeft size={14} /> Back to Dashboard
          </Link>
          <div>
            <h1 className="text-4xl font-black tracking-tighter uppercase text-white flex items-center gap-3">
              <BrainCircuit className="text-blue-500" size={40} />
              <span className="bg-gradient-to-r from-blue-400 to-indigo-500 bg-clip-text text-transparent">ML Architecture Reference</span>
            </h1>
            <p className="mt-3 text-slate-400 max-w-3xl text-sm leading-relaxed">
              For hackathon judges and technical reviewers: A detailed breakdown of the algorithms, models, and heuristics that power the CogniTwin-Omega engine. Every component is specifically chosen to address different vectors of insider threats and account compromises.
            </p>
          </div>
        </header>

        {/* Model Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

          {/* S1: GraphSAGE */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/5 rounded-bl-full -z-10 group-hover:bg-blue-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-blue-500/10 rounded-lg text-blue-400"><Network size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">1. S1 (Structural Anomaly)</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">GraphSAGE (GCN with sampling aggregation)</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Variant</strong><span className="text-slate-300">2-layer SAGEConv + 1-layer LSTM (temporal) over sliding window of 12 snapshots</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Objective</strong><span className="text-slate-300">Self-supervised edge weight prediction</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Loss</strong><span className="text-slate-300">Binary Cross-Entropy</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Output</strong><span className="text-slate-300 font-mono text-xs bg-slate-950 px-1 py-0.5 rounded">v_GNN [1,128]</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/graph_engine.py</span></div>
            </div>
          </div>

          {/* S2a: Autoencoder */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-purple-500/5 rounded-bl-full -z-10 group-hover:bg-purple-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-purple-500/10 rounded-lg text-purple-400"><Cpu size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">2a. v_Cog (Cognitive Entropy)</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">Autoencoder (fully connected)</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Architecture</strong><span className="text-slate-300">Encoder (3&rarr;64&rarr;16) | Decoder (16&rarr;64&rarr;3)</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Objective</strong><span className="text-slate-300">Reconstruction loss on normal samples</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Loss</strong><span className="text-slate-300">Mean Squared Error (MSE)</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Output</strong><span className="text-slate-300 font-mono text-xs bg-slate-950 px-1 py-0.5 rounded">v_Cog [1,16]</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/behavioral_engine.py</span></div>
            </div>
          </div>

          {/* S2b: Digital Twin Deviation */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-amber-500/5 rounded-bl-full -z-10 group-hover:bg-amber-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-amber-500/10 rounded-lg text-amber-400"><Activity size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">2b. v_TwinDev (Twin Deviation)</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">Manual statistical distance metrics</span></div>
              <div className="flex"><strong className="w-32 text-slate-500 shrink-0">Metrics</strong><div className="text-slate-300 space-y-1">
                <div>&bull; Euclidean distance to 30-day mean</div>
                <div>&bull; Cosine sim of resource access (BoW)</div>
                <div>&bull; Peer-cluster divergence (KL divergence)</div>
                <div>&bull; Historical failure rate</div>
              </div></div>
              <div className="flex"><strong className="w-32 text-slate-500">Output</strong><span className="text-slate-300 font-mono text-xs bg-slate-950 px-1 py-0.5 rounded">v_TwinDev [1,4]</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/behavioral_engine.py</span></div>
            </div>
          </div>

          {/* S2c: Environmental Risk */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-500/5 rounded-bl-full -z-10 group-hover:bg-emerald-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-emerald-500/10 rounded-lg text-emerald-400"><Database size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">2c. v_Env (Environmental)</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">Heuristic rule-based</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Features</strong><span className="text-slate-300">network_latency_ms (Mahalanobis), geo_distance_km, device fingerprint consistency, IP spoof likelihood</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Output</strong><span className="text-slate-300 font-mono text-xs bg-slate-950 px-1 py-0.5 rounded">v_Env [1,8]</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/behavioral_engine.py</span></div>
            </div>
          </div>

          {/* Classifier */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors md:col-span-2">
            <div className="absolute top-0 right-0 w-32 h-32 bg-red-500/5 rounded-bl-full -z-10 group-hover:bg-red-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-red-500/10 rounded-lg text-red-400"><Shield size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">3 &amp; 4. Attack Classifier &amp; Fusion MLP</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
              <div className="space-y-3">
                <h3 className="font-bold text-slate-400 uppercase tracking-widest border-b border-slate-800 pb-2">Attack Classifier</h3>
                <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">Random Forest (w/ SMOTE 15%)</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Classes</strong><span className="text-slate-300">NORMAL, CRED_MISUSE, TRAVEL, LAT_MOVE, PRIV_ESC</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Input</strong><span className="text-slate-300">24 raw features + derived embeddings</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">fusion/train_classifier.py</span></div>
              </div>
              <div className="space-y-3">
                <h3 className="font-bold text-slate-400 uppercase tracking-widest border-b border-slate-800 pb-2">Fusion MLP</h3>
                <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">3-layer MLP (172 &rarr; 64 &rarr; 16 &rarr; 1)</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Input</strong><span className="text-slate-300 font-mono text-xs bg-slate-950 px-1 py-0.5 rounded">v_master [1,172]</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Output</strong><span className="text-slate-300">Confidence score ŷ &isin; (0,1)</span></div>
                <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">fusion/fusion_layer.py</span></div>
              </div>
            </div>
          </div>
          
          {/* ACM */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-500/5 rounded-bl-full -z-10 group-hover:bg-indigo-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-indigo-500/10 rounded-lg text-indigo-400"><Users size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">5. Access Control Matrix (ACM)</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">Online Bayesian Beta-Binomial</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Distribution</strong><span className="text-slate-300">Beta dist parameterized per cell by freq/time</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Updates</strong><span className="text-slate-300">Incremental, per-event</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Cold-start</strong><span className="text-slate-300">Init from hr_role_cluster peer centroid</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/acm.py</span></div>
            </div>
          </div>

          {/* Clustering */}
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6 shadow-2xl relative overflow-hidden group hover:border-slate-700 transition-colors">
            <div className="absolute top-0 right-0 w-32 h-32 bg-teal-500/5 rounded-bl-full -z-10 group-hover:bg-teal-500/10 transition-colors"></div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-teal-500/10 rounded-lg text-teal-400"><BarChart size={24} /></div>
              <h2 className="text-lg font-bold text-white uppercase tracking-wider">6. Chinese Wall Clustering</h2>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex"><strong className="w-32 text-slate-500">Algorithm</strong><span className="text-slate-300">HDBSCAN</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Input</strong><span className="text-slate-300">GraphSAGE spatial embeddings</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Purpose</strong><span className="text-slate-300">Unsupervised discovery of Conflict of Interest (COI) asset boundaries</span></div>
              <div className="flex"><strong className="w-32 text-slate-500">Code</strong><span className="text-slate-400 font-mono text-xs">models/graph_engine.py</span></div>
            </div>
          </div>

        </div>

        {/* Summary Table */}
        <div className="mt-12 bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-2xl">
          <div className="p-4 border-b border-slate-800 bg-slate-950/50">
            <h2 className="text-lg font-bold text-white uppercase tracking-wider">Summary Table for Judges</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-950/80 text-xs uppercase tracking-wider text-slate-500 border-b border-slate-800">
                <tr>
                  <th className="px-6 py-4 font-semibold">Component</th>
                  <th className="px-6 py-4 font-semibold">Algorithm</th>
                  <th className="px-6 py-4 font-semibold">Training Data</th>
                  <th className="px-6 py-4 font-semibold">Update Freq</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50 text-slate-300">
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">S1 (Topology)</td>
                  <td className="px-6 py-3 font-mono text-xs">GraphSAGE + LSTM</td>
                  <td className="px-6 py-3">20 snapshots, self-supervised</td>
                  <td className="px-6 py-3">Per event</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">v_Cog (Behavior)</td>
                  <td className="px-6 py-3 font-mono text-xs">Autoencoder</td>
                  <td className="px-6 py-3">1000 normal samples</td>
                  <td className="px-6 py-3">Per event</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">v_TwinDev (Baseline)</td>
                  <td className="px-6 py-3 font-mono text-xs">Statistical distance</td>
                  <td className="px-6 py-3">30-day rolling window</td>
                  <td className="px-6 py-3">Per event</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">v_Env (Geo/Device)</td>
                  <td className="px-6 py-3 font-mono text-xs">Heuristic rules</td>
                  <td className="px-6 py-3">24-feature schema</td>
                  <td className="px-6 py-3">Per event</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">Attack Classifier</td>
                  <td className="px-6 py-3 font-mono text-xs">Random Forest + SMOTE</td>
                  <td className="px-6 py-3">50 samples per attack class</td>
                  <td className="px-6 py-3">Offline (trained once)</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">Fusion MLP</td>
                  <td className="px-6 py-3 font-mono text-xs">3-layer MLP</td>
                  <td className="px-6 py-3">Supervised on labeled attacks</td>
                  <td className="px-6 py-3">Offline (trained once)</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">ACM (Access Matrix)</td>
                  <td className="px-6 py-3 font-mono text-xs">Beta-Binomial</td>
                  <td className="px-6 py-3">All historical events</td>
                  <td className="px-6 py-3">Per event (incremental)</td>
                </tr>
                <tr className="hover:bg-slate-800/30 transition-colors">
                  <td className="px-6 py-3 font-medium text-slate-200">COI Clustering</td>
                  <td className="px-6 py-3 font-mono text-xs">HDBSCAN</td>
                  <td className="px-6 py-3">GraphSAGE embeddings</td>
                  <td className="px-6 py-3">Every 5 min (periodic)</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div className="pb-20 text-center text-xs text-slate-600 italic">
          Rationale: GraphSAGE for topological structure, Autoencoder for unsupervised anomaly in behavior, Random Forest for interpretability (SHAP), HDBSCAN for unsupervised cluster discovery, online Bayesian for cold-start handling.
        </div>

      </div>
    </div>
  );
}
