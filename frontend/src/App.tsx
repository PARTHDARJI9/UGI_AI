import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useUIStore, type AIState } from './store/uiStore';
import { useSystemMetrics } from './hooks/useSystemMetrics';
import { getWsUrl } from './utils/api';

// Components
import { TopBar } from './components/TopBar';
import { Sidebar } from './components/Sidebar';
import { UGIOrb } from './components/UGIOrb';
import { SystemHealth } from './components/SystemHealth';
import { ChatPanel } from './components/ChatPanel';
import { SettingsModal } from './components/SettingsModal';
import { SystemPanel } from './components/SystemPanel';
import { NeuralMap } from './components/NeuralMap';
import { ActivityTimeline } from './components/ActivityTimeline';
import { VoiceWaveform } from './components/VoiceWaveform';
import { DigitalHumanAvatar } from './components/DigitalHumanAvatar';

const STATE_LABEL: Record<AIState, string> = {
  OFFLINE:   'SYSTEM OFFLINE',
  IDLE:      'STANDING BY',
  LISTENING: 'LISTENING FOR COMMAND...',
  THINKING:  'PROCESSING DATA...',
  EXECUTING: 'EXECUTING MISSION...',
  SPEAKING:  'RESPONDING...',
  ALERT:     'SECURITY ALERT',
  ERROR:     'SYSTEM ERROR',
};

export default function App() {
  const {
    aiState,
    setAIState,
    lastMessage,
    setLastMessage,
    setCurrentTool,
    addActivity,
    audioLevel,
    setSubsystemStatus,
    setServicesStatus,
    setWakeWordActive,
    setModelName,
    wakeWordActive,
    addMessage,
    currentView,
  } = useUIStore();

  const metrics = useSystemMetrics();
  const [isConnected, setIsConnected] = useState(false);

  // Main WebSocket bridge
  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout>;
    let isUnmounted = false;

    function connect() {
      if (isUnmounted) return;
      try {
        const url = getWsUrl('/admin/ws');
        ws = new WebSocket(url);

        ws.onopen = () => {
          setIsConnected(true);
          setSubsystemStatus('network', 'ONLINE');
          setAIState('IDLE');
        };

        ws.onmessage = (e) => {
          try {
            const data = JSON.parse(e.data);
            if (data.type === 'stats') {
              if (data.services) setServicesStatus(data.services);
              if (data.wake_word_active !== undefined) setWakeWordActive(data.wake_word_active);
              if (data.model_name) setModelName(data.model_name);
            }
            if (data.type === 'ai_state') {
              setAIState(data.state as AIState);
              if (data.message) setLastMessage(data.message);
            }
            if (data.type === 'chat') {
              addMessage({
                id: Date.now().toString() + Math.random(),
                role: data.sender === 'user' ? 'user' : 'assistant',
                content: data.text,
                timestamp: data.timestamp || new Date().toLocaleTimeString(),
              });
              setLastMessage(data.text);
            }
            if (data.type === 'tool_event') {
              setCurrentTool({
                tool: data.tool,
                status: data.status,
                progress: data.progress,
                output: data.output,
                timestamp: data.timestamp,
              });
              
              if (data.status === 'completed' || data.status === 'failed') {
                setTimeout(() => {
                  setCurrentTool(null);
                }, 4000);
              }

              addActivity({
                id: Date.now().toString(),
                time: data.timestamp || new Date().toLocaleTimeString(),
                label: `Tool ${data.tool} (${data.status})`,
                category: 'TOOL',
                status: data.status === 'completed' ? 'success' : data.status === 'failed' ? 'error' : 'info',
              });
            }
          } catch (_) {}
        };

        ws.onclose = () => {
          setIsConnected(false);
          setSubsystemStatus('network', 'OFFLINE');
          setAIState('OFFLINE');
          if (!isUnmounted) {
            reconnectTimer = setTimeout(connect, 3000);
          }
        };

        ws.onerror = () => ws?.close();
      } catch (_) {
        if (!isUnmounted) {
          reconnectTimer = setTimeout(connect, 4000);
        }
      }
    }

    connect();
    return () => {
      isUnmounted = true;
      ws?.close();
      clearTimeout(reconnectTimer);
    };
  }, []);

  return (
    <div className="w-screen h-screen flex flex-col overflow-hidden bg-slate-950 font-sans text-slate-200">
      
      {/* Background Ambience */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-cyan-600/10 rounded-full blur-[120px]" />
        <div className="absolute bottom-1/4 right-1/4 w-[500px] h-[500px] bg-violet-600/10 rounded-full blur-[150px]" />
      </div>

      <TopBar aiState={aiState} isConnected={isConnected} />

      <div className="flex-1 flex overflow-hidden min-h-0 relative z-10 p-4 gap-4">
        
        {/* Left Sidebar */}
        <Sidebar />

        {/* Center & Right Container */}
        <div className="flex-1 flex flex-col gap-4 min-w-0">
          
          {/* COMMAND VIEW */}
          <div className={currentView === 'command' ? "flex-1 flex flex-col min-h-0 gap-4" : "hidden"}>
            {/* Top Row: Digital Human & Telemetry */}
            <div className="flex-1 flex gap-4 min-h-0">
              {/* Center Area: Digital Human Avatar */}
              <div className="flex-1 flex flex-col items-center justify-center bg-slate-900/40 backdrop-blur-md rounded-2xl border border-cyan-500/10 relative overflow-hidden">
                {wakeWordActive && (
                  <motion.div 
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="absolute top-6 flex flex-col items-center gap-1 z-20"
                  >
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(6,182,212,0.8)] animate-pulse" />
                      <span className="text-[10px] font-mono font-bold tracking-widest text-cyan-400">WAKE WORD ACTIVE</span>
                    </div>
                    <span className="text-xs text-slate-400 font-mono">Listening for: "UGI"</span>
                  </motion.div>
                )}

                <DigitalHumanAvatar aiState={aiState} audioLevel={audioLevel} />

                <AnimatePresence>
                  {aiState !== 'IDLE' && aiState !== 'OFFLINE' && (
                    <motion.div 
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      className="absolute bottom-6 flex flex-col items-center z-20 pointer-events-none"
                    >
                      <motion.div
                        key={aiState}
                        initial={{ opacity: 0, y: 5 }}
                        animate={{ opacity: 1, y: 0 }}
                        className={`text-lg font-mono font-bold tracking-[0.2em] px-4 py-1 rounded-full backdrop-blur-md bg-black/40 border border-white/10 ${aiState === 'ERROR' ? 'text-rose-400 border-rose-500/30' : 'text-white'}`}
                      >
                        {STATE_LABEL[aiState]}
                      </motion.div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* Right Panel: Telemetry */}
              <div className="w-80 shrink-0">
                <SystemHealth metrics={metrics} />
              </div>
            </div>

            {/* Bottom Area: Chat Interface */}
            <div className="h-64 shrink-0">
              <ChatPanel aiState={aiState} lastMessage={lastMessage} />
            </div>
          </div>

          {/* CHAT VIEW */}
          <div className={currentView === 'chat' ? "flex-1 flex flex-col min-h-0" : "hidden"}>
            <ChatPanel aiState={aiState} lastMessage={lastMessage} />
          </div>

          {/* SYSTEM VIEW */}
          <div className={currentView === 'system' ? "flex-1 flex gap-4 min-h-0" : "hidden"}>
            <div className="flex-1 min-w-0">
              <SystemPanel metrics={metrics} />
            </div>
            <div className="w-80 shrink-0">
              <SystemHealth metrics={metrics} />
            </div>
          </div>

          {/* MEMORY VIEW */}
          <div className={currentView === 'memory' ? "flex-1 flex gap-4 min-h-0" : "hidden"}>
            <div className="flex-1 min-w-0">
              <NeuralMap aiState={aiState} />
            </div>
            <div className="w-80 shrink-0">
              <ActivityTimeline />
            </div>
          </div>

          {/* VOICE VIEW */}
          <div className={currentView === 'voice' ? "flex-1 flex flex-col items-center justify-center gap-8 bg-slate-900/40 backdrop-blur-md rounded-2xl border border-cyan-500/10 p-8 relative overflow-hidden" : "hidden"}>
            {wakeWordActive && (
              <div className="absolute top-8 text-cyan-400 font-mono text-sm tracking-widest animate-pulse font-bold">
                WAKE WORD ACTIVE - LISTENING
              </div>
            )}
            {/* We fallback to UGIOrb for the pure voice view since it focuses on waveform */}
            <UGIOrb aiState={aiState} audioLevel={audioLevel} />
            <div className="w-full max-w-2xl mt-8">
              <VoiceWaveform aiState={aiState} audioLevel={audioLevel} />
            </div>
            <div className={`mt-4 text-xl font-mono font-bold tracking-[0.2em] ${aiState === 'ERROR' ? 'text-rose-400' : 'text-cyan-400'}`}>
              {STATE_LABEL[aiState]}
            </div>
          </div>

        </div>
      </div>

      <SettingsModal />
    </div>
  );
}
