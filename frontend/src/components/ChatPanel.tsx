import { useState, type FormEvent, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Mic, MicOff, Zap, Terminal, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { useUIStore, type AIState } from '../store/uiStore';
import { VoiceWaveform } from './VoiceWaveform';
import { safeFetch } from '../utils/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  toolCall?: {
    name: string;
    status: 'executing' | 'completed' | 'failed';
    output?: string;
  };
}

const AI_LABEL: Record<AIState, string> = {
  OFFLINE:   '⬤ OFFLINE',
  IDLE:      '⬤ STANDING BY',
  LISTENING: '⬤ LISTENING',
  THINKING:  '⬤ THINKING',
  EXECUTING: '⬤ EXECUTING',
  SPEAKING:  '⬤ SPEAKING',
  ALERT:     '⬤ ALERT',
  ERROR:     '⬤ ERROR',
};

const AI_COLOR: Record<AIState, string> = {
  OFFLINE:   '#475569',
  IDLE:      '#06b6d4',
  LISTENING: '#3b82f6',
  THINKING:  '#8b5cf6',
  EXECUTING: '#f59e0b',
  SPEAKING:  '#10b981',
  ALERT:     '#ef4444',
  ERROR:     '#ef4444',
};

export function ChatPanel({ aiState, lastMessage }: { aiState: AIState; lastMessage: string }) {
  const { currentTool, setCurrentTool, addActivity, audioLevel, messages, addMessage } = useUIStore();
  const [input, setInput] = useState('');
  const [isMicActive, setIsMicActive] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const isSendingRef = useRef(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (aiState === 'LISTENING' && lastMessage && lastMessage !== 'UGI AI Core Standing By.') {
      setInput(lastMessage);
    }
  }, [aiState, lastMessage]);

  const send = async (text: string) => {
    if (!text.trim() || isSendingRef.current) return;
    isSendingRef.current = true;
    setIsSending(true);

    const userMsg = {
      id: Date.now().toString(),
      role: 'user' as const,
      content: text,
      timestamp: new Date().toLocaleTimeString(),
    };
    addMessage(userMsg);
    setInput('');
    setTimeout(() => scrollRef.current?.scrollIntoView({ behavior: 'smooth' }), 50);

    // Activity log
    addActivity({
      id: Date.now().toString(),
      time: new Date().toLocaleTimeString(),
      label: `Command received: "${text.slice(0, 30)}..."`,
      category: 'AI',
      status: 'info',
    });

    try {
      const res = await safeFetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      });

      if (!res.ok) {
        throw new Error('Backend unavailable');
      }
    } catch {
      addMessage({
        id: (Date.now() + 2).toString(),
        role: 'assistant',
        content: 'કમાન્ડ મોકલવામાં નિષ્ફળતા. સિસ્ટમ ઑફલાઇન હોઈ શકે છે.',
        timestamp: new Date().toLocaleTimeString(),
      });
    } finally {
      isSendingRef.current = false;
      setIsSending(false);
      setTimeout(() => scrollRef.current?.scrollIntoView({ behavior: 'smooth' }), 50);
    }
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    send(input);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="flex flex-col h-full bg-slate-900/40 backdrop-blur-md rounded-2xl border border-cyan-500/10 overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-white/5 shrink-0">
        <div className="flex items-center gap-2">
          <Zap size={13} className="text-cyan-400" />
          <span className="text-[11px] font-mono font-bold tracking-[0.2em] uppercase text-cyan-400">
            Interactive Command Center
          </span>
        </div>
        <motion.span
          className="text-[11px] font-mono font-bold"
          style={{ color: AI_COLOR[aiState] }}
          animate={{ opacity: [1, 0.6, 1] }}
          transition={{ repeat: Infinity, duration: 1.8 }}
        >
          {AI_LABEL[aiState]}
        </motion.span>
      </div>

      {/* Real-time Tool Execution Card Overlay */}
      {currentTool && (
        <div className="px-4 py-2 bg-amber-500/10 border-b border-amber-500/20 flex items-center justify-between font-mono text-xs">
          <div className="flex items-center gap-2 text-amber-300">
            {currentTool.status === 'executing' ? (
              <Loader2 size={13} className="animate-spin text-amber-400" />
            ) : currentTool.status === 'completed' ? (
              <CheckCircle2 size={13} className="text-emerald-400" />
            ) : (
              <AlertCircle size={13} className="text-red-400" />
            )}
            <span className="font-bold uppercase tracking-wider">{currentTool.tool}</span>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-[10px] text-amber-200/60 uppercase">{currentTool.status}</span>
            <div className="w-16 h-1.5 bg-black/40 rounded-full overflow-hidden">
              <div
                className="h-full bg-amber-400 transition-all duration-300"
                style={{ width: `${currentTool.progress}%` }}
              />
            </div>
          </div>
        </div>
      )}

      {/* Messages Stream */}
      <div className="flex-1 overflow-y-auto px-4 py-2.5 space-y-2.5">
        <AnimatePresence initial={false}>
          {messages.map((m) => (
            <motion.div
              key={m.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2 }}
              className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[82%] px-4 py-3 rounded-2xl text-sm font-sans leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-cyan-500/10 text-cyan-50 border border-cyan-500/20 rounded-tr-sm shadow-[0_2px_15px_rgba(6,182,212,0.05)]'
                    : 'bg-slate-800/50 text-slate-200 border border-slate-700/50 rounded-tl-sm'
                }`}
              >
                <div className="flex items-center gap-2 mb-1 opacity-70">
                  <span className="text-[10px] font-mono font-bold uppercase tracking-wider">{m.role === 'user' ? 'YOU' : 'UGI AI'}</span>
                </div>
                <div>{m.content}</div>
                <div className="text-[9px] font-mono opacity-40 mt-2 text-right">{m.timestamp}</div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {isSending && (
          <div className="flex gap-1.5 items-center py-1">
            {[0, 1, 2].map((i) => (
              <motion.div
                key={i}
                className="w-1.5 h-1.5 rounded-full bg-cyan-400"
                animate={{ y: [-2, 2, -2] }}
                transition={{ delay: i * 0.15, repeat: Infinity, duration: 0.7 }}
              />
            ))}
          </div>
        )}
        <div ref={scrollRef} />
      </div>

      {/* Voice Waveform Strip */}
      <div className="px-3 py-1 border-t border-white/[0.04]">
        <VoiceWaveform aiState={aiState} audioLevel={audioLevel} />
      </div>

      {/* Input Bar */}
      <form onSubmit={onSubmit} className="p-2 border-t border-white/5 flex gap-2 items-center bg-black/20">
        <button
          type="button"
          onClick={() => setIsMicActive((v) => !v)}
          className={`p-2 rounded-lg transition-all cursor-pointer ${
            isMicActive
              ? 'bg-red-500/20 text-red-400 border border-red-500/30 shadow-[0_0_10px_rgba(239,68,68,0.3)]'
              : 'bg-white/5 text-white/50 border border-white/10 hover:border-cyan-500/30 hover:text-cyan-400'
          }`}
        >
          {isMicActive ? <MicOff size={14} /> : <Mic size={14} />}
        </button>

        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask UGI anything... (e.g. Open Chrome, Summarize, Search)"
          className="flex-1 bg-slate-900/50 text-sm font-sans text-slate-200 placeholder-slate-500 px-4 py-2.5 rounded-xl border border-slate-700/50 outline-none focus:border-cyan-500/50 transition-colors"
        />

        <button
          type="submit"
          disabled={!input.trim() || isSending}
          className="p-2 rounded-lg bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 hover:bg-cyan-500/30 transition-all disabled:opacity-30 cursor-pointer"
        >
          <Send size={14} />
        </button>
      </form>
    </motion.div>
  );
}
