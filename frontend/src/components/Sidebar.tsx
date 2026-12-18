import { motion } from 'framer-motion';
import { useUIStore } from '../store/uiStore';

// Icons using inline SVG for maximum lightweight performance
const Icons = {
  command: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
    </svg>
  ),
  chat: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
    </svg>
  ),
  memory: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
    </svg>
  ),
  voice: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
    </svg>
  ),
  system: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  ),
  settings: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
    </svg>
  ),
  chevron: (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
    </svg>
  )
};

export function Sidebar() {
  const { isSidebarCollapsed, setSidebarCollapsed, setSettingsOpen, currentView, setCurrentView } = useUIStore();

  const navItems = [
    { id: 'command', icon: Icons.command, label: 'Command Center' },
    { id: 'chat', icon: Icons.chat, label: 'Chat' },
    { id: 'memory', icon: Icons.memory, label: 'Memory' },
    { id: 'voice', icon: Icons.voice, label: 'Voice' },
    { id: 'system', icon: Icons.system, label: 'System' },
  ] as const;

  const quickActions = [
    { id: 'voice', icon: Icons.voice, label: 'Start Voice', color: 'text-cyan-400', bg: 'bg-cyan-400/10' },
    { id: 'chat', icon: Icons.chat, label: 'New Chat', color: 'text-blue-400', bg: 'bg-blue-400/10' },
    { id: 'memory', icon: Icons.memory, label: 'Memory', color: 'text-violet-400', bg: 'bg-violet-400/10' },
  ] as const;

  return (
    <motion.div 
      initial={false}
      animate={{ width: isSidebarCollapsed ? 80 : 260 }}
      className="flex flex-col h-full bg-slate-900/40 backdrop-blur-md border-r border-cyan-500/10 relative z-10 transition-all duration-300 overflow-hidden shrink-0 rounded-2xl shadow-xl"
    >
      {/* Collapse Toggle */}
      <div className="absolute top-4 right-0 transform translate-x-1/2">
        <button 
          onClick={() => setSidebarCollapsed(!isSidebarCollapsed)}
          className="bg-slate-800 border border-cyan-500/20 rounded-full p-1.5 text-cyan-400 hover:bg-slate-700 hover:text-white transition-colors"
        >
          <motion.div animate={{ rotate: isSidebarCollapsed ? 180 : 0 }}>
            {Icons.chevron}
          </motion.div>
        </button>
      </div>

      {/* Navigation */}
      <div className="flex-1 py-8 px-4 flex flex-col gap-2 overflow-y-auto">
        <div className={`text-[10px] font-mono font-bold text-slate-500 uppercase tracking-widest mb-4 transition-opacity ${isSidebarCollapsed ? 'opacity-0' : 'opacity-100 pl-2'}`}>
          Navigation
        </div>
        
        {navItems.map((item) => {
          const isActive = currentView === item.id;
          return (
            <button 
              key={item.id}
              onClick={() => setCurrentView(item.id)}
              className={`flex items-center gap-4 px-3 py-3 rounded-xl transition-all ${
                isActive 
                  ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 shadow-[0_0_15px_rgba(6,182,212,0.1)]' 
                  : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200 border border-transparent'
              }`}
            >
              <div className="shrink-0">{item.icon}</div>
              <span className={`font-medium whitespace-nowrap transition-opacity ${isSidebarCollapsed ? 'opacity-0 w-0 hidden' : 'opacity-100'}`}>
                {item.label}
              </span>
            </button>
          );
        })}

        {/* Quick Actions */}
        <div className={`text-[10px] font-mono font-bold text-slate-500 uppercase tracking-widest mt-8 mb-4 transition-opacity ${isSidebarCollapsed ? 'opacity-0' : 'opacity-100 pl-2'}`}>
          Quick Actions
        </div>
        
        <div className="flex flex-col gap-2">
          {quickActions.map((action) => (
            <button 
              key={action.id}
              onClick={() => setCurrentView(action.id)}
              className="flex items-center gap-4 px-3 py-3 rounded-xl hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-700"
            >
              <div className={`shrink-0 p-1.5 rounded-lg ${action.bg} ${action.color}`}>
                {action.icon}
              </div>
              <span className={`font-medium text-sm text-slate-300 whitespace-nowrap transition-opacity ${isSidebarCollapsed ? 'opacity-0 w-0 hidden' : 'opacity-100'}`}>
                {action.label}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Settings Bottom */}
      <div className="p-4 border-t border-slate-800/50">
        <button 
          onClick={() => setSettingsOpen(true)}
          className="w-full flex items-center gap-4 px-3 py-3 rounded-xl text-slate-400 hover:bg-slate-800/50 hover:text-white transition-all border border-transparent"
        >
          <div className="shrink-0">{Icons.settings}</div>
          <span className={`font-medium whitespace-nowrap transition-opacity ${isSidebarCollapsed ? 'opacity-0 w-0 hidden' : 'opacity-100'}`}>
            Settings
          </span>
        </button>
      </div>
    </motion.div>
  );
}
