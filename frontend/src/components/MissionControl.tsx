import { useEffect } from 'react';
import { motion } from 'framer-motion';
import { Target, Bot, ChevronRight } from 'lucide-react';
import { useUIStore } from '../store/uiStore';
import { safeFetch } from '../utils/api';

export function MissionControl() {
  const { activeMission, setActiveMission, setMissionsList, setTaskDetailOpen } = useUIStore();

  useEffect(() => {
    async function loadMissions() {
      try {
        const res = await safeFetch('/api/missions');
        if (res.ok) {
          const data = await res.json();
          if (data.data && data.data.length > 0) {
            setMissionsList(data.data);
            if (!activeMission) {
              setActiveMission({
                ...data.data[0],
                progress: data.data[0].status === 'COMPLETED' ? 100 : 45,
                agent: 'ExecutorAgent',
              });
            }
          }
        }
      } catch (_) {}
    }
    loadMissions();
  }, []);

  const displayMission = activeMission || {
    id: 1,
    name: 'System Optimization & Security Audit',
    description: 'Autonomous multi-agent execution pipeline verification.',
    progress: 75,
    status: 'IN PROGRESS',
    agent: 'PlannerAgent',
  };

  return (
    <motion.div
      initial={{ opacity: 0, x: -30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5 }}
      className="flex flex-col h-full rounded-2xl border border-violet-500/20 p-3.5 backdrop-blur-xl shadow-[inset_0_0_20px_rgba(139,92,246,0.03)] overflow-hidden"
      style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.75), rgba(2,6,23,0.9))' }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-2.5 pb-1.5 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Target size={14} className="text-violet-400" />
          <span className="text-xs font-mono font-bold tracking-[0.2em] uppercase text-violet-400">
            Mission Control
          </span>
        </div>
        <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-violet-500/20 text-violet-300 border border-violet-500/30">
          {displayMission.status}
        </span>
      </div>

      {/* Active Mission Card */}
      <div className="flex-1 flex flex-col justify-between p-2.5 rounded-xl bg-white/[0.02] border border-white/5">
        <div>
          <div className="flex items-center justify-between text-[9px] font-mono text-white/40 mb-1">
            <span className="flex items-center gap-1">
              <Bot size={11} className="text-violet-400" />
              <span>{displayMission.agent || 'ExecutorAgent'}</span>
            </span>
            <span>ID #{displayMission.id}</span>
          </div>

          <div className="text-xs font-mono font-semibold text-white/90 line-clamp-2 mb-1">
            {displayMission.name}
          </div>
          <div className="text-[10px] font-mono text-white/50 line-clamp-2">
            {displayMission.description || 'Active autonomous goal dispatched to Agentic OS.'}
          </div>
        </div>

        {/* Progress Bar */}
        <div className="pt-2">
          <div className="flex justify-between text-[9px] font-mono text-white/40 mb-1">
            <span>EXECUTION PROGRESS</span>
            <span className="text-violet-400 font-bold">{displayMission.progress}%</span>
          </div>
          <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-violet-500 to-cyan-400 rounded-full"
              animate={{ width: `${displayMission.progress}%` }}
              transition={{ duration: 0.6 }}
            />
          </div>
        </div>

        {/* Action Button */}
        <button
          onClick={() => setTaskDetailOpen(true)}
          className="mt-2.5 flex items-center justify-center gap-1.5 py-1.5 rounded-lg bg-violet-500/15 hover:bg-violet-500/25 border border-violet-500/30 text-violet-300 text-[10px] font-mono transition-all cursor-pointer"
        >
          <span>View Mission Breakdown</span>
          <ChevronRight size={12} />
        </button>
      </div>
    </motion.div>
  );
}
