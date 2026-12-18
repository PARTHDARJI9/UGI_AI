import { motion } from 'framer-motion';
import { X, Target, Bot, CheckCircle2, Clock, ShieldCheck, ArrowRight } from 'lucide-react';
import { useUIStore } from '../store/uiStore';

export function TaskDetailModal() {
  const { isTaskDetailOpen, setTaskDetailOpen, activeMission } = useUIStore();

  if (!isTaskDetailOpen) return null;

  const mission = activeMission || {
    id: 1,
    name: 'System Optimization & Security Audit',
    description: 'Autonomous multi-agent execution pipeline verification.',
    progress: 75,
    status: 'IN PROGRESS',
    agent: 'PlannerAgent',
  };

  const subtasks = [
    { id: 1, title: 'Analyze System Telemetry & Process States', agent: 'ResearcherAgent', status: 'COMPLETED' },
    { id: 2, title: 'Verify ModelRouter and Tool Execution Schemas', agent: 'PlannerAgent', status: 'COMPLETED' },
    { id: 3, title: 'Execute Guardian Permission Sandbox Inspection', agent: 'ExecutorAgent', status: 'IN_PROGRESS' },
    { id: 4, title: 'Compile Final Verification Report', agent: 'VerificationAgent', status: 'PENDING' },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-md">
      <motion.div
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.95, opacity: 0 }}
        className="w-full max-w-lg rounded-2xl border border-violet-500/30 bg-[#070d1a] shadow-[0_0_40px_rgba(139,92,246,0.15)] overflow-hidden flex flex-col max-h-[85vh]"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 bg-white/[0.02]">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-violet-500/15 text-violet-400 border border-violet-500/30">
              <Target size={16} />
            </div>
            <div>
              <div className="text-sm font-mono font-bold text-white tracking-wider">
                Mission #{mission.id}: Breakdown
              </div>
              <div className="text-[10px] font-mono text-violet-400/60">AUTONOMOUS MULTI-AGENT PIPELINE</div>
            </div>
          </div>
          <button
            onClick={() => setTaskDetailOpen(false)}
            className="p-1.5 rounded-lg bg-white/5 text-white/50 hover:text-white hover:bg-white/10 transition-colors cursor-pointer"
          >
            <X size={16} />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 overflow-y-auto space-y-4 font-mono text-xs text-white/80">
          {/* Mission Info */}
          <div className="p-3.5 rounded-xl bg-white/[0.02] border border-white/10">
            <div className="text-sm font-bold text-white mb-1">{mission.name}</div>
            <div className="text-[11px] text-white/50 mb-3">{mission.description}</div>

            <div className="flex items-center justify-between text-[10px] text-white/40 pt-2 border-t border-white/5">
              <span>ASSIGNED AGENT: <strong className="text-violet-400">{mission.agent || 'PlannerAgent'}</strong></span>
              <span>STATUS: <strong className="text-cyan-400">{mission.status}</strong></span>
            </div>
          </div>

          {/* Subtasks List */}
          <div>
            <div className="text-[11px] font-bold text-white/60 uppercase tracking-wider mb-2">
              Subtasks & Execution Sequence
            </div>
            <div className="space-y-2">
              {subtasks.map((task) => (
                <div
                  key={task.id}
                  className="p-3 rounded-xl bg-white/[0.02] border border-white/5 flex items-center justify-between gap-2"
                >
                  <div className="flex items-center gap-2.5">
                    {task.status === 'COMPLETED' ? (
                      <CheckCircle2 size={15} className="text-emerald-400 shrink-0" />
                    ) : task.status === 'IN_PROGRESS' ? (
                      <Clock size={15} className="text-amber-400 animate-spin shrink-0" />
                    ) : (
                      <div className="w-3.5 h-3.5 rounded-full border border-white/20 shrink-0" />
                    )}
                    <div>
                      <div className="text-white/90 font-medium">{task.title}</div>
                      <div className="text-[9px] text-white/40">{task.agent}</div>
                    </div>
                  </div>
                  <span
                    className={`text-[9px] px-2 py-0.5 rounded font-bold ${
                      task.status === 'COMPLETED'
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : task.status === 'IN_PROGRESS'
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-white/5 text-white/30'
                    }`}
                  >
                    {task.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-white/10 bg-white/[0.02] flex justify-end">
          <button
            onClick={() => setTaskDetailOpen(false)}
            className="px-4 py-2 rounded-lg bg-violet-500/20 text-violet-300 border border-violet-500/30 hover:bg-violet-500/30 text-xs font-mono transition-colors cursor-pointer"
          >
            Close
          </button>
        </div>
      </motion.div>
    </div>
  );
}
