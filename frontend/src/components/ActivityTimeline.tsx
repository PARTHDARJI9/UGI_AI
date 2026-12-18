import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Clock, CheckCircle2, AlertTriangle, XCircle, Info, Terminal, Brain, Shield, Wrench } from 'lucide-react';
import { useUIStore, type ActivityEvent } from '../store/uiStore';

const CATEGORY_ICONS: Record<string, React.ElementType> = {
  VOICE: Terminal,
  AI: Brain,
  TOOL: Wrench,
  MISSION: Terminal,
  VISION: Brain,
  SECURITY: Shield,
  SYSTEM: Info,
  ERROR: XCircle,
};

const CATEGORY_COLORS: Record<string, string> = {
  VOICE: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
  AI: 'text-violet-400 bg-violet-500/10 border-violet-500/20',
  TOOL: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  MISSION: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  VISION: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  SECURITY: 'text-red-400 bg-red-500/10 border-red-500/20',
  SYSTEM: 'text-slate-400 bg-slate-500/10 border-slate-500/20',
  ERROR: 'text-red-400 bg-red-500/10 border-red-500/20',
};

export function ActivityTimeline() {
  const { activities } = useUIStore();
  const [filter, setFilter] = useState<string>('ALL');
  const scrollRef = useRef<HTMLDivElement>(null);

  const filtered = filter === 'ALL'
    ? activities
    : activities.filter((a) => a.category === filter);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activities]);

  return (
    <motion.div
      initial={{ opacity: 0, x: 30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5 }}
      className="flex flex-col h-full rounded-2xl border border-violet-500/20 p-3.5 backdrop-blur-xl shadow-[inset_0_0_20px_rgba(139,92,246,0.03)] overflow-hidden"
      style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.75), rgba(2,6,23,0.9))' }}
    >
      {/* Header & Filter Tabs */}
      <div className="flex flex-col gap-2 mb-2.5 pb-2 border-b border-white/5 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-violet-400">
            <Clock size={14} />
            <span className="text-xs font-mono font-bold tracking-[0.2em] uppercase">Activity Stream</span>
          </div>
          <span className="text-[9px] font-mono text-white/40">{filtered.length} EVENTS</span>
        </div>

        {/* Filters */}
        <div className="flex gap-1 overflow-x-auto pb-0.5 text-[9px] font-mono">
          {['ALL', 'AI', 'TOOL', 'SECURITY', 'SYSTEM'].map((cat) => (
            <button
              key={cat}
              onClick={() => setFilter(cat)}
              className={`px-2 py-0.5 rounded-md transition-colors cursor-pointer ${
                filter === cat
                  ? 'bg-violet-500/20 text-violet-300 border border-violet-500/30 font-bold'
                  : 'bg-white/5 text-white/40 hover:text-white/80'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Timeline Stream */}
      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        <AnimatePresence initial={false}>
          {filtered.map((item) => {
            const Icon = CATEGORY_ICONS[item.category] || Info;
            const col = CATEGORY_COLORS[item.category] || CATEGORY_COLORS.SYSTEM;

            return (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.25 }}
                className="p-2 rounded-xl bg-white/[0.02] border border-white/5 hover:border-white/10 transition-colors flex items-start gap-2"
              >
                <div className={`p-1.5 rounded-lg border shrink-0 ${col}`}>
                  <Icon size={12} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between text-[9px] font-mono text-white/35 mb-0.5">
                    <span className="font-semibold uppercase tracking-wider">{item.category}</span>
                    <span>{item.time}</span>
                  </div>
                  <div className="text-xs font-mono text-white/85 leading-snug break-words">
                    {item.label}
                  </div>
                </div>
              </motion.div>
            );
          })}
        </AnimatePresence>
        <div ref={scrollRef} />
      </div>
    </motion.div>
  );
}
