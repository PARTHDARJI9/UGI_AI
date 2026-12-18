import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ShieldAlert, ShieldCheck, CheckCircle, XCircle, Lock, MicOff, Trash2 } from 'lucide-react';
import { useUIStore } from '../store/uiStore';
import { safeFetch, getWsUrl } from '../utils/api';

interface SecurityAlert {
  req_id: string;
  command: string;
  risk_level: string;
}

export function GuardianPanel() {
  const { setSubsystemStatus, addActivity } = useUIStore();
  const [alert, setAlert] = useState<SecurityAlert | null>(null);
  const [processing, setProcessing] = useState(false);
  const [securityLevel, setSecurityLevel] = useState<'SECURE' | 'DEFENSE' | 'LOCKDOWN'>('SECURE');

  useEffect(() => {
    // Check initial level safely
    safeFetch('/api/security/level')
      .then((res) => res.json())
      .then((data) => {
        if (data.level) setSecurityLevel(data.level);
      })
      .catch(() => {});

    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(getWsUrl('/admin/ws'));
      ws.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          if (data.type === 'security_alert') {
            setAlert({
              req_id: data.req_id,
              command: data.command,
              risk_level: data.risk_level,
            });
          }
        } catch (_) {}
      };
    } catch (_) {}

    return () => {
      ws?.close();
    };
  }, []);

  const handleResolve = async (approved: boolean) => {
    if (!alert || processing) return;
    setProcessing(true);

    try {
      await safeFetch('/admin/security/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ req_id: alert.req_id, approved }),
      });

      addActivity({
        id: Date.now().toString(),
        time: new Date().toLocaleTimeString(),
        label: `${approved ? 'Approved' : 'Denied'} execution: ${alert.command.slice(0, 25)}...`,
        category: 'SECURITY',
        status: approved ? 'warning' : 'error',
      });

      setAlert(null);
    } catch (err) {
      console.error(err);
    } finally {
      setProcessing(false);
    }
  };

  const setLevel = async (level: 'SECURE' | 'DEFENSE' | 'LOCKDOWN') => {
    try {
      const res = await safeFetch('/api/security/level', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ level }),
      });
      if (res.ok) {
        setSecurityLevel(level);
        setSubsystemStatus('security', level);
      }
    } catch (_) {}
  };

  const executeEmergency = async (action: string) => {
    try {
      if (action === 'lock') {
        await safeFetch('/admin/control/lock', { method: 'POST' });
      } else if (action === 'mute') {
        await safeFetch('/admin/control/toggle_mic', { method: 'POST' });
      } else if (action === 'clear_cache') {
        await safeFetch('/admin/control/clear_context', { method: 'POST' });
      }
      addActivity({
        id: Date.now().toString(),
        time: new Date().toLocaleTimeString(),
        label: `Emergency Action triggered: ${action.toUpperCase()}`,
        category: 'SECURITY',
        status: 'warning',
      });
    } catch (_) {}
  };

  return (
    <motion.div
      initial={{ opacity: 0, x: 30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5 }}
      className="flex flex-col h-full rounded-2xl border border-red-500/20 p-3.5 backdrop-blur-xl shadow-[inset_0_0_20px_rgba(239,68,68,0.03)] overflow-hidden"
      style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.75), rgba(2,6,23,0.9))' }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-2.5 pb-1.5 border-b border-white/5">
        <div className="flex items-center gap-2 text-red-400">
          <ShieldAlert size={14} className={alert ? 'animate-pulse' : ''} />
          <span className="text-xs font-mono font-bold tracking-[0.2em] uppercase">Guardian Shield</span>
        </div>
        <div className="flex gap-1 text-[9px] font-mono">
          {(['SECURE', 'DEFENSE', 'LOCKDOWN'] as const).map((lvl) => (
            <button
              key={lvl}
              onClick={() => setLevel(lvl)}
              className={`px-1.5 py-0.5 rounded transition-colors cursor-pointer ${
                securityLevel === lvl
                  ? lvl === 'LOCKDOWN'
                    ? 'bg-red-500 text-white font-bold'
                    : lvl === 'DEFENSE'
                    ? 'bg-amber-500 text-black font-bold'
                    : 'bg-emerald-500 text-black font-bold'
                  : 'bg-white/5 text-white/40 hover:text-white/80'
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>
      </div>

      {/* Main Alert / Status Section */}
      <div className="flex-1 flex flex-col justify-center">
        <AnimatePresence mode="wait">
          {alert ? (
            <motion.div
              key="alert"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-red-500/15 border border-red-500/40 rounded-xl p-2.5 text-center shadow-[0_0_15px_rgba(239,68,68,0.2)]"
            >
              <div className="text-[10px] font-mono text-red-400 mb-1 uppercase font-bold tracking-wider">
                ⚠ Privileged Action Intercepted
              </div>
              <div className="font-mono text-xs bg-black/60 p-2 rounded-lg mb-2.5 break-all text-red-200 border border-red-500/20">
                {alert.command}
              </div>

              <div className="flex gap-2">
                <button
                  onClick={() => handleResolve(false)}
                  disabled={processing}
                  className="flex-1 flex items-center justify-center gap-1.5 bg-red-500/20 hover:bg-red-500/30 text-red-300 border border-red-500/40 py-1.5 rounded-lg text-xs font-mono transition-colors cursor-pointer"
                >
                  <XCircle size={13} /> DENY
                </button>
                <button
                  onClick={() => handleResolve(true)}
                  disabled={processing}
                  className="flex-1 flex items-center justify-center gap-1.5 bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 py-1.5 rounded-lg text-xs font-mono transition-colors cursor-pointer"
                >
                  <CheckCircle size={13} /> ALLOW
                </button>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="safe"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex flex-col items-center text-center py-2"
            >
              <ShieldCheck size={28} className="text-emerald-400/60 mb-1" />
              <div className="text-[11px] font-mono tracking-widest text-emerald-400 font-semibold">
                SYSTEM SECURE
              </div>
              <div className="text-[9px] font-mono text-white/40 mt-0.5">
                Guardian sandbox monitoring active commands.
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Emergency Action Bar */}
      <div className="pt-2 border-t border-white/5 flex gap-1.5">
        <button
          onClick={() => executeEmergency('lock')}
          title="Lock Workstation"
          className="flex-1 flex items-center justify-center gap-1 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 hover:text-white border border-white/10 text-[9px] font-mono transition-all cursor-pointer"
        >
          <Lock size={10} /> Lock
        </button>
        <button
          onClick={() => executeEmergency('mute')}
          title="Mute Wake Word Mic"
          className="flex-1 flex items-center justify-center gap-1 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 hover:text-white border border-white/10 text-[9px] font-mono transition-all cursor-pointer"
        >
          <MicOff size={10} /> Mute
        </button>
        <button
          onClick={() => executeEmergency('clear_cache')}
          title="Clear RAM Context Cache"
          className="flex-1 flex items-center justify-center gap-1 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 hover:text-white border border-white/10 text-[9px] font-mono transition-all cursor-pointer"
        >
          <Trash2 size={10} /> Clean
        </button>
      </div>
    </motion.div>
  );
}
