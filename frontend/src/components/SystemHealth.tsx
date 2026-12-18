import { useUIStore } from '../store/uiStore';

interface SystemHealthProps {
  metrics: {
    cpu: number;
    ram: number;
    network_sent: number;
    network_recv: number;
  };
}

export function SystemHealth({ metrics }: SystemHealthProps) {
  const { services, modelName, wakeWordActive } = useUIStore();

  const getStatusColor = (status: string) => {
    switch(status.toUpperCase()) {
      case 'ONLINE':
      case 'READY':
      case 'ACTIVE':
        return 'text-emerald-400 bg-emerald-400/10 border-emerald-400/20';
      case 'OFFLINE':
      case 'ERROR':
        return 'text-rose-400 bg-rose-400/10 border-rose-400/20';
      default:
        return 'text-slate-400 bg-slate-400/10 border-slate-400/20';
    }
  };

  const getStatusDot = (status: string) => {
    switch(status.toUpperCase()) {
      case 'ONLINE':
      case 'READY':
      case 'ACTIVE':
        return 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.5)]';
      case 'OFFLINE':
      case 'ERROR':
        return 'bg-rose-400 shadow-[0_0_8px_rgba(251,113,133,0.5)]';
      default:
        return 'bg-slate-400';
    }
  };

  const MetricCard = ({ label, value, unit }: { label: string, value: string | number, unit?: string }) => (
    <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4 flex flex-col justify-center">
      <div className="text-[10px] font-mono font-bold text-slate-500 uppercase tracking-widest mb-1">{label}</div>
      <div className="text-2xl font-mono text-white flex items-baseline gap-1">
        {value}
        {unit && <span className="text-xs text-slate-400 font-sans">{unit}</span>}
      </div>
    </div>
  );

  const ServiceRow = ({ label, status, subtext }: { label: string, status: string, subtext?: string }) => (
    <div className="flex items-center justify-between py-2.5 border-b border-slate-800/50 last:border-0">
      <div className="flex items-center gap-3">
        <div className={`w-2 h-2 rounded-full ${getStatusDot(status)}`} />
        <div>
          <div className="text-sm font-medium text-slate-300">{label}</div>
          {subtext && <div className="text-[10px] text-slate-500 font-mono mt-0.5">{subtext}</div>}
        </div>
      </div>
      <div className={`text-[10px] font-mono font-bold px-2 py-1 rounded border ${getStatusColor(status)}`}>
        {status}
      </div>
    </div>
  );

  return (
    <div className="flex flex-col h-full bg-slate-900/40 backdrop-blur-md rounded-2xl border border-cyan-500/10 p-4">
      
      {/* Telemetry Grid */}
      <div className="grid grid-cols-2 gap-3 mb-6">
        <MetricCard label="CPU CORE" value={metrics.cpu} unit="%" />
        <MetricCard label="MEM LOAD" value={metrics.ram} unit="%" />
        <MetricCard label="NET DOWN" value={(metrics.network_recv / 1024 / 1024).toFixed(1)} unit="MB/s" />
        <MetricCard label="NET UP" value={(metrics.network_sent / 1024 / 1024).toFixed(1)} unit="MB/s" />
      </div>

      <div className="text-[10px] font-mono font-bold text-slate-500 uppercase tracking-widest mb-3">
        Service Health
      </div>

      <div className="flex-1 bg-slate-900/50 border border-slate-800 rounded-xl p-4 overflow-y-auto">
        <ServiceRow label="Ollama Server" status={services.ollama} subtext={`Model: ${modelName}`} />
        <ServiceRow label="Speech-to-Text" status={services.stt} subtext="Faster-Whisper" />
        <ServiceRow label="Text-to-Speech" status={services.tts} subtext="Edge-TTS" />
        <ServiceRow label="Wake Word" status={services.wake_word} subtext={wakeWordActive ? "Listening actively..." : "Standing by"} />
        <ServiceRow label="Memory Vault" status={services.memory} subtext="Vector DB" />
      </div>

    </div>
  );
}
