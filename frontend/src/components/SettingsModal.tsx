import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Mic, Brain, Shield, RefreshCw, Volume2 } from 'lucide-react';
import { useUIStore } from '../store/uiStore';
import { safeFetch } from '../utils/api';

export function SettingsModal() {
  const { isSettingsOpen, setSettingsOpen, addActivity } = useUIStore();
  const [activeTab, setActiveTab] = useState<'VOICE' | 'AI' | 'SYSTEM' | 'SECURITY'>('VOICE');
  const [settings, setSettings] = useState<any>({
    voice: {
      TTS_DEFAULT_VOICE_GU: 'gu-IN-DhwaniNeural',
      TTS_DEFAULT_VOICE_HI: 'hi-IN-SwaraNeural',
      TTS_DEFAULT_VOICE_EN: 'en-US-AriaNeural',
      VOICE_RATE: '+0%',
      WAKE_WORD: 'hey_jarvis',
    },
    ai: {
      AI_PROVIDER: 'openai',
      FAST_MODEL: 'gpt-3.5-turbo',
      ADVANCED_MODEL: 'gpt-4o',
      TEMPERATURE: 0.7,
    },
    security: {
      SECURITY_SANDBOX_MODE: true,
      SECURITY_LEVEL: 'SECURE',
    },
  });
  const [statusMsg, setStatusMsg] = useState('');

  useEffect(() => {
    if (isSettingsOpen) {
      safeFetch('/api/settings/all')
        .then((res) => res.json())
        .then((data) => {
          if (data.data) setSettings(data.data);
        })
        .catch(() => {});
    }
  }, [isSettingsOpen]);

  const handleAction = async (action: string) => {
    setStatusMsg(`Executing ${action}...`);
    try {
      const res = await safeFetch(`/admin/control/${action}`, { method: 'POST' });
      const data = await res.json();
      setStatusMsg(data.message || 'Action executed.');
      addActivity({
        id: Date.now().toString(),
        time: new Date().toLocaleTimeString(),
        label: `Admin Control: ${action} (${data.status})`,
        category: 'SYSTEM',
        status: data.status === 'success' ? 'success' : 'error',
      });
    } catch (e: any) {
      setStatusMsg(`Error: ${e.message}`);
    }
  };

  if (!isSettingsOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-md">
      <motion.div
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.95, opacity: 0 }}
        className="w-full max-w-xl rounded-2xl border border-cyan-500/30 bg-[#070d1a] shadow-[0_0_40px_rgba(6,182,212,0.15)] overflow-hidden flex flex-col max-h-[85vh]"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 bg-white/[0.02]">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
              <Brain size={16} />
            </div>
            <div>
              <div className="text-sm font-mono font-bold text-white tracking-widest uppercase">
                UGI Core Settings & Controls
              </div>
              <div className="text-[10px] font-mono text-cyan-400/60">SYSTEM CONFIGURATION PANEL</div>
            </div>
          </div>
          <button
            onClick={() => setSettingsOpen(false)}
            className="p-1.5 rounded-lg bg-white/5 text-white/50 hover:text-white hover:bg-white/10 transition-colors cursor-pointer"
          >
            <X size={16} />
          </button>
        </div>

        {/* Tab Selector */}
        <div className="flex px-6 pt-3 border-b border-white/5 gap-2 text-xs font-mono">
          {[
            { id: 'VOICE', label: 'Voice & Speech', icon: Volume2 },
            { id: 'AI', label: 'AI Models', icon: Brain },
            { id: 'SECURITY', label: 'Guardian Security', icon: Shield },
            { id: 'SYSTEM', label: 'Lifecycle Controls', icon: RefreshCw },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center gap-1.5 px-3 py-2 border-b-2 font-medium transition-all cursor-pointer ${
                  active
                    ? 'border-cyan-400 text-cyan-400 font-bold'
                    : 'border-transparent text-white/40 hover:text-white/80'
                }`}
              >
                <Icon size={13} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Tab Content Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4 font-mono text-xs text-white/80">
          {activeTab === 'VOICE' && (
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] text-white/50 mb-1">GUJARATI VOICE (EDGE-TTS)</label>
                <select
                  value={settings.voice?.TTS_DEFAULT_VOICE_GU}
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-2.5 outline-none focus:border-cyan-500/40 text-cyan-200"
                >
                  <option value="gu-IN-DhwaniNeural" className="bg-[#070d1a]">Dhwani Neural (Female)</option>
                  <option value="gu-IN-NiranjanNeural" className="bg-[#070d1a]">Niranjan Neural (Male)</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-white/50 mb-1">HINDI VOICE</label>
                <select
                  value={settings.voice?.TTS_DEFAULT_VOICE_HI}
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-2.5 outline-none focus:border-cyan-500/40 text-cyan-200"
                >
                  <option value="hi-IN-SwaraNeural" className="bg-[#070d1a]">Swara Neural (Female)</option>
                  <option value="hi-IN-MadhurNeural" className="bg-[#070d1a]">Madhur Neural (Male)</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-white/50 mb-1">WAKE WORD MODEL</label>
                <div className="p-2.5 rounded-lg bg-white/5 border border-white/10 text-white/80 flex items-center justify-between">
                  <span>OpenWakeWord: "Hey Jarvis" / "UGI"</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold">
                    ONLINE
                  </span>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'AI' && (
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] text-white/50 mb-1">PRIMARY AI PROVIDER</label>
                <select
                  value={settings.ai?.AI_PROVIDER}
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-2.5 outline-none focus:border-cyan-500/40 text-cyan-200"
                >
                  <option value="openai" className="bg-[#070d1a]">OpenAI (GPT-4o / GPT-4o-mini)</option>
                  <option value="gemini" className="bg-[#070d1a]">Google Gemini</option>
                  <option value="anthropic" className="bg-[#070d1a]">Anthropic Claude</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-white/50 mb-1">FAST REASONING MODEL</label>
                <input
                  value={settings.ai?.FAST_MODEL}
                  readOnly
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-2.5 text-white/70 outline-none"
                />
              </div>

              <div>
                <label className="block text-[11px] text-white/50 mb-1">ADVANCED / VISION MODEL</label>
                <input
                  value={settings.ai?.ADVANCED_MODEL}
                  readOnly
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-2.5 text-white/70 outline-none"
                />
              </div>
            </div>
          )}

          {activeTab === 'SECURITY' && (
            <div className="space-y-3">
              <div className="p-3 rounded-xl bg-white/5 border border-white/10 flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">Guardian Sandbox Mode</div>
                  <div className="text-[10px] text-white/50">Requires explicit user confirmation for shell commands.</div>
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 font-bold">
                  ENFORCED
                </span>
              </div>

              <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                <div className="text-[11px] text-white/50 mb-1">MEMORY ENCRYPTION</div>
                <div className="text-xs text-emerald-400 font-bold">AES-256 (Fernet) Encrypted SQLite DB</div>
              </div>
            </div>
          )}

          {activeTab === 'SYSTEM' && (
            <div className="grid grid-cols-2 gap-2.5">
              <button
                onClick={() => handleAction('restart_voice')}
                className="p-3 rounded-xl bg-white/5 hover:bg-cyan-500/15 border border-white/10 hover:border-cyan-500/30 text-left transition-colors cursor-pointer"
              >
                <div className="font-bold text-white mb-0.5">Restart Voice Pipeline</div>
                <div className="text-[10px] text-white/40">Reloads STT, TTS and Wake Word listeners.</div>
              </button>

              <button
                onClick={() => handleAction('clear_context')}
                className="p-3 rounded-xl bg-white/5 hover:bg-violet-500/15 border border-white/10 hover:border-violet-500/30 text-left transition-colors cursor-pointer"
              >
                <div className="font-bold text-white mb-0.5">Clear RAM Context</div>
                <div className="text-[10px] text-white/40">Frees allocated memory and garbage collection.</div>
              </button>

              <button
                onClick={() => handleAction('reload_models')}
                className="p-3 rounded-xl bg-white/5 hover:bg-amber-500/15 border border-white/10 hover:border-amber-500/30 text-left transition-colors cursor-pointer"
              >
                <div className="font-bold text-white mb-0.5">Reload Knowledge Base</div>
                <div className="text-[10px] text-white/40">Syncs ChromaDB and document indexes.</div>
              </button>

              <button
                onClick={() => handleAction('clear_tts_cache')}
                className="p-3 rounded-xl bg-white/5 hover:bg-red-500/15 border border-white/10 hover:border-red-500/30 text-left transition-colors cursor-pointer"
              >
                <div className="font-bold text-white mb-0.5">Clear TTS Audio Cache</div>
                <div className="text-[10px] text-white/40">Removes cached speech synthesis files.</div>
              </button>
            </div>
          )}

          {statusMsg && (
            <div className="p-2.5 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-center font-bold">
              {statusMsg}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-white/10 bg-white/[0.02] flex justify-end">
          <button
            onClick={() => setSettingsOpen(false)}
            className="px-4 py-2 rounded-lg bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 hover:bg-cyan-500/30 text-xs font-mono transition-colors cursor-pointer"
          >
            Close
          </button>
        </div>
      </motion.div>
    </div>
  );
}
