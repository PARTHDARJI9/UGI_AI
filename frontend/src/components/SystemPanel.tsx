import { motion } from 'framer-motion';
import { Cpu, MemoryStick, HardDrive, Wifi, Activity, BatteryCharging, Battery, Layers } from 'lucide-react';
import type { SystemMetrics } from '../hooks/useSystemMetrics';

// Mini SVG Sparkline Component
function Sparkline({ data, color, max = 100 }: { data: number[]; color: string; max?: number }) {
  if (!data || data.length === 0) return null;
  const width = 180;
  const height = 24;
  const points = data.map((val, idx) => {
    const x = (idx / (data.length - 1)) * width;
    const y = height - (Math.min(max, Math.max(0, val)) / max) * (height - 4) - 2;
    return `${x},${y}`;
  }).join(' ');

  return (
    <svg width={width} height={height} className="overflow-visible">
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={points}
        opacity="0.8"
      />
    </svg>
  );
}

function MetricCard({
  label,
  value,
  unit = '%',
  icon: Icon,
  color,
  history,
  max = 100,
}: {
  label: string;
  value: number;
  unit?: string;
  icon: React.ElementType;
  color: string;
  history?: number[];
  max?: number;
}) {
  const clamped = Math.min(100, Math.max(0, value));
  const isHigh = unit === '%' && clamped > 85;

  return (
    <div className="p-2.5 rounded-xl bg-white/[0.02] border border-white/5 hover:border-white/10 transition-colors">
      <div className="flex items-center justify-between mb-1.5">
        <div className="flex items-center gap-1.5">
          <Icon size={12} className="opacity-70" style={{ color }} />
          <span className="text-[10px] font-mono tracking-wider uppercase text-white/50">{label}</span>
        </div>
        <span className={`text-xs font-mono font-bold ${isHigh ? 'text-red-400' : 'text-white/90'}`}>
          {value.toFixed(unit === '%' ? 0 : 1)} {unit}
        </span>
      </div>

      {/* Mini Progress Bar */}
      {unit === '%' && (
        <div className="h-1 bg-white/5 rounded-full overflow-hidden mb-1.5">
          <motion.div
            className="h-full rounded-full"
            style={{ background: isHigh ? '#ef4444' : color }}
            animate={{ width: `${clamped}%` }}
            transition={{ duration: 0.5, ease: 'easeOut' }}
          />
        </div>
      )}

      {/* Sparkline Graph */}
      {history && (
        <div className="flex justify-end pt-1">
          <Sparkline data={history} color={color} max={max} />
        </div>
      )}
    </div>
  );
}

export function SystemPanel({ metrics }: { metrics: SystemMetrics }) {
  const formatSpeed = (bytesPerSec: number) => {
    if (bytesPerSec > 1_048_576) return `${(bytesPerSec / 1_048_576).toFixed(1)} MB/s`;
    if (bytesPerSec > 1024) return `${(bytesPerSec / 1024).toFixed(0)} KB/s`;
    return `${bytesPerSec.toFixed(0)} B/s`;
  };

  return (
    <motion.div
      initial={{ opacity: 0, x: -30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5 }}
      className="flex flex-col h-full rounded-2xl border border-cyan-500/20 p-3.5 backdrop-blur-xl overflow-hidden shadow-[inset_0_0_20px_rgba(6,182,212,0.03)]"
      style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.75), rgba(2,6,23,0.9))' }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3 pb-2 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Activity size={14} className="text-cyan-400" />
          <span className="text-xs font-mono font-bold tracking-[0.2em] uppercase text-cyan-400">
            System Telemetry
          </span>
        </div>
        <div className="flex items-center gap-1.5 text-[10px] font-mono text-white/40">
          {metrics.is_plugged ? (
            <BatteryCharging size={13} className="text-emerald-400" />
          ) : (
            <Battery size={13} className="text-amber-400" />
          )}
          <span>{metrics.battery}%</span>
        </div>
      </div>

      {/* Telemetry Metric Cards */}
      <div className="space-y-2 mb-3">
        <MetricCard
          label="CPU Load"
          value={metrics.cpu}
          icon={Cpu}
          color="#06b6d4"
          history={metrics.cpuHistory}
        />
        <MetricCard
          label="RAM Memory"
          value={metrics.ram}
          icon={MemoryStick}
          color="#8b5cf6"
          history={metrics.ramHistory}
        />
        <MetricCard
          label="Disk Storage"
          value={metrics.disk}
          icon={HardDrive}
          color="#3b82f6"
        />

        {/* Network Sent & Recv */}
        <div className="p-2.5 rounded-xl bg-white/[0.02] border border-white/5">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-1.5">
              <Wifi size={12} className="text-amber-400 opacity-80" />
              <span className="text-[10px] font-mono tracking-wider uppercase text-white/50">Network I/O</span>
            </div>
            <div className="text-[10px] font-mono space-x-2">
              <span className="text-cyan-400">↑ {formatSpeed(metrics.network_sent)}</span>
              <span className="text-violet-400">↓ {formatSpeed(metrics.network_recv)}</span>
            </div>
          </div>
          <div className="flex justify-end pt-1">
            <Sparkline data={metrics.netRecvHistory} color="#f59e0b" max={500} />
          </div>
        </div>
      </div>

      {/* Top Processes Table */}
      <div className="flex-1 flex flex-col min-h-0 pt-2 border-t border-white/5">
        <div className="flex items-center gap-1.5 mb-2">
          <Layers size={11} className="text-white/40" />
          <span className="text-[10px] font-mono tracking-wider uppercase text-white/40">Top Active Processes</span>
        </div>
        <div className="flex-1 overflow-y-auto space-y-1 pr-1 font-mono text-[10px]">
          {metrics.top_processes.length > 0 ? (
            metrics.top_processes.map((proc, i) => (
              <div
                key={i}
                className="flex items-center justify-between py-1 px-2 rounded bg-white/[0.02] border border-white/[0.04] text-white/70"
              >
                <div className="flex items-center gap-1.5 truncate max-w-[140px]">
                  <span className="text-white/30 text-[9px]">{proc.pid}</span>
                  <span className="truncate text-white/90">{proc.name}</span>
                </div>
                <span className="text-cyan-400 font-semibold">{proc.mem}%</span>
              </div>
            ))
          ) : (
            <div className="text-center py-4 text-white/30 text-[10px]">Awaiting process data...</div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
