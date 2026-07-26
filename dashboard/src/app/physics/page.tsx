"use client";

import dynamic from 'next/dynamic';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';

// Dynamically import Babylon.js scene with SSR disabled
const SceneComponent = dynamic(() => import('./SceneComponent'), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center w-full h-screen bg-slate-950 text-white font-mono text-sm">
      <div className="flex flex-col items-center gap-4">
        <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
        <div>Initializing WebGL Physics Engine...</div>
      </div>
    </div>
  ),
});

export default function PhysicsPage() {
  return (
    <div className="w-full h-screen bg-slate-950 overflow-hidden relative">
      <Link 
        href="/" 
        className="absolute top-6 left-6 z-50 flex items-center gap-2 px-4 py-2 bg-slate-900/80 backdrop-blur border border-slate-700 hover:bg-slate-800 rounded text-xs font-bold uppercase tracking-wider text-slate-300 transition-colors"
      >
        <ArrowLeft size={16} /> Back to Dashboard
      </Link>
      <SceneComponent />
    </div>
  );
}
