import type { AIState } from '../store/uiStore';
import { motion } from 'framer-motion';

interface TopBarProps {
  aiState: AIState;
  isConnected: boolean;
}

export function TopBar({ isConnected }: TopBarProps) {
  return (
    <div className="flex items-center justify-between px-6 py-4 bg-slate-900/40 backdrop-blur-md border-b border-cyan-500/10 z-20">
      
      {/* LEFT: Branding */}
      <div className="flex items-center gap-4">
        <div className="relative flex items-center justify-center w-8 h-8 rounded border border-cyan-500/50 bg-cyan-500/10 shadow-[0_0_10px_rgba(6,182,212,0.2)]">
          <span className="font-mono font-bold text-cyan-400 text-sm">UG</span>
        </div>
        <div className="flex flex-col">
          <span className="font-mono font-bold text-white tracking-widest text-sm">UGI AI</span>
          <div className="flex items-center gap-2">
            <div className={`w-1.5 h-1.5 rounded-full ${isConnected ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]' : 'bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.8)]'}`} />
            <span className={`text-[10px] font-mono tracking-widest uppercase ${isConnected ? 'text-emerald-400/80' : 'text-rose-500/80'}`}>
              {isConnected ? 'SYSTEM ONLINE' : 'SYSTEM OFFLINE'}
            </span>
          </div>
        </div>
      </div>

      {/* RIGHT: Minimal Status Header */}
      <div className="flex items-center gap-6">
        <div className="hidden md:flex items-center gap-6 text-[10px] font-mono font-bold tracking-widest text-slate-400">
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 bg-cyan-400 rounded-full" />
            V2.0 COMMAND CENTER
          </div>
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 bg-violet-400 rounded-full" />
            SECURE LINK
          </div>
        </div>
      </div>
    </div>
  );
}
