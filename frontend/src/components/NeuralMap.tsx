import { motion } from 'framer-motion';
import { Activity, Cpu } from 'lucide-react';
import type { AIState } from '../store/uiStore';

const NODES = [
  { id: 'INPUT', label: 'INPUT' },
  { id: 'VOICE', label: 'VOICE' },
  { id: 'VISION', label: 'VISION' },
  { id: 'INTENT', label: 'INTENT' },
  { id: 'MEMORY', label: 'MEMORY' },
  { id: 'REASONING', label: 'REASONING' },
  { id: 'PLANNER', label: 'PLANNER' },
  { id: 'TOOLS', label: 'TOOLS' },
  { id: 'RESULT', label: 'RESULT' },
  { id: 'RESPONSE', label: 'RESPONSE' },
];

export function NeuralMap({ aiState }: { aiState: AIState }) {
  // Determine active node indices based on real AI execution stage
  const getActiveIndices = () => {
    switch (aiState) {
      case 'LISTENING':
        return [0, 1]; // Input -> Voice
      case 'THINKING':
        return [3, 4, 5, 6]; // Intent -> Memory -> Reasoning -> Planner
      case 'EXECUTING':
        return [6, 7, 8]; // Planner -> Tools -> Result
      case 'SPEAKING':
        return [8, 9]; // Result -> Response
      default:
        return [];
    }
  };

  const activeIndices = getActiveIndices();
  const currentLeadIdx = activeIndices.length > 0 ? activeIndices[activeIndices.length - 1] : -1;

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="relative flex flex-col justify-between h-full p-3 rounded-2xl border border-cyan-500/20 backdrop-blur-xl shadow-[inset_0_0_20px_rgba(6,182,212,0.03)] overflow-hidden"
      style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.75), rgba(2,6,23,0.9))' }}
    >
      {/* Header */}
      <div className="flex items-center justify-between pb-1.5 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Activity size={13} className="text-cyan-400" />
          <span className="text-[11px] font-mono font-bold tracking-[0.2em] uppercase text-cyan-400">
            Cognitive Neural Map
          </span>
        </div>
        <div className="flex items-center gap-1.5 text-[9px] font-mono text-white/40">
          <span className="inline-block w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
          <span>10-STAGE PIPELINE</span>
        </div>
      </div>

      {/* Nodes and Flow Lines Container */}
      <div className="relative flex items-center justify-between px-2 py-2">
        {/* Background Connecting Bus Line */}
        <div className="absolute left-4 right-4 top-1/2 -translate-y-1/2 h-[2px] bg-white/10 z-0" />

        {/* Animated Data Packets Flowing */}
        {currentLeadIdx >= 0 && (
          <motion.div
            className="absolute h-1.5 w-10 bg-cyan-400 rounded-full z-0 shadow-[0_0_12px_#06b6d4] blur-[1px]"
            animate={{
              left: `${(currentLeadIdx / (NODES.length - 1)) * 90 + 3}%`,
            }}
            transition={{ type: 'spring', stiffness: 120, damping: 20 }}
            style={{ top: 'calc(50% - 3px)' }}
          />
        )}

        {/* 10 Pipeline Nodes */}
        {NODES.map((node, i) => {
          const isActive = activeIndices.includes(i);
          const isLead = i === currentLeadIdx;

          return (
            <div key={node.id} className="relative z-10 flex flex-col items-center gap-1">
              <motion.div
                className={`w-3 h-3 rounded-full border transition-all duration-300 ${
                  isActive
                    ? 'bg-cyan-400 border-cyan-300 shadow-[0_0_10px_rgba(6,182,212,0.8)]'
                    : 'bg-[#0f172a] border-white/20'
                }`}
                animate={{
                  scale: isLead ? [1, 1.35, 1] : 1,
                }}
                transition={{ repeat: isLead ? Infinity : 0, duration: 1.2 }}
              />
              <span
                className={`text-[8px] font-mono tracking-wider whitespace-nowrap transition-colors duration-300 ${
                  isActive ? 'text-cyan-300 font-bold' : 'text-white/30'
                }`}
              >
                {node.label}
              </span>
            </div>
          );
        })}
      </div>
    </motion.div>
  );
}
