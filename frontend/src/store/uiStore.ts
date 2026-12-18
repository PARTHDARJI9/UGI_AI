import { create } from 'zustand';

export type AIState = 'OFFLINE' | 'IDLE' | 'LISTENING' | 'THINKING' | 'EXECUTING' | 'SPEAKING' | 'ALERT' | 'ERROR';

export type SubsystemStatus = 'ONLINE' | 'ACTIVE' | 'READY' | 'SECURE' | 'DEFENSE' | 'LOCKDOWN' | 'CONNECTING' | 'OFFLINE' | 'ERROR';

export type ViewState = 'command' | 'chat' | 'memory' | 'voice' | 'system';

export interface ToolExecution {
  tool: string;
  status: 'executing' | 'completed' | 'failed';
  progress: number;
  output?: string;
  timestamp: string;
}

export interface ActivityEvent {
  id: string;
  time: string;
  label: string;
  category: 'VOICE' | 'AI' | 'TOOL' | 'MISSION' | 'VISION' | 'SECURITY' | 'SYSTEM' | 'ERROR';
  status: 'info' | 'success' | 'warning' | 'error';
}

export interface Mission {
  id: number;
  name: string;
  description: string;
  progress: number;
  status: string;
  agent: string;
  created_time?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

interface UIState {
  // AI Core
  aiState: AIState;
  setAIState: (state: AIState) => void;
  lastMessage: string;
  setLastMessage: (message: string) => void;
  messages: ChatMessage[];
  addMessage: (msg: ChatMessage) => void;
  audioLevel: number; // 0.0 to 1.0
  setAudioLevel: (level: number) => void;
  
  // Subsystems & Services
  subsystems: {
    vision: SubsystemStatus;
    audio: SubsystemStatus;
    security: SubsystemStatus;
    neural: SubsystemStatus;
    memory: SubsystemStatus;
    network: SubsystemStatus;
  };
  setSubsystemStatus: (subsystem: keyof UIState['subsystems'], status: SubsystemStatus) => void;
  
  services: {
    ollama: string;
    stt: string;
    tts: string;
    memory: string;
    wake_word: string;
  };
  setServicesStatus: (services: UIState['services']) => void;
  
  wakeWordActive: boolean;
  setWakeWordActive: (active: boolean) => void;

  modelName: string;
  setModelName: (model: string) => void;
  
  isSidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
  
  // Real-time Tool Execution
  currentTool: ToolExecution | null;
  setCurrentTool: (tool: ToolExecution | null) => void;
  
  // Missions
  activeMission: Mission | null;
  setActiveMission: (mission: Mission | null) => void;
  missionsList: Mission[];
  setMissionsList: (missions: Mission[]) => void;
  
  // Activity Timeline Events
  activities: ActivityEvent[];
  addActivity: (event: ActivityEvent) => void;
  
  // Controls & Modals
  isSettingsOpen: boolean;
  setSettingsOpen: (open: boolean) => void;
  isTaskDetailOpen: boolean;
  setTaskDetailOpen: (open: boolean) => void;
  
  // Navigation
  currentView: ViewState;
  setCurrentView: (view: ViewState) => void;
}

export const useUIStore = create<UIState>((set) => ({
  aiState: 'IDLE',
  setAIState: (state) => set({ aiState: state }),
  lastMessage: 'UGI AI Core Standing By.',
  setLastMessage: (message) => set({ lastMessage: message }),
  messages: [
    {
      id: '0',
      role: 'assistant',
      content: 'નમસ્તે. UGI AI Core ઓનલાઈન છે. હું તમારી સેવામાં તૈયાર છું.',
      timestamp: new Date().toLocaleTimeString(),
    },
  ],
  addMessage: (msg) => set((state) => ({ messages: [...state.messages, msg] })),
  audioLevel: 0,
  setAudioLevel: (level) => set({ audioLevel: level }),

  subsystems: {
    vision: 'ONLINE',
    audio: 'READY',
    security: 'SECURE',
    neural: 'ONLINE',
    memory: 'READY',
    network: 'ONLINE',
  },
  setSubsystemStatus: (subsystem, status) =>
    set((state) => ({
      subsystems: { ...state.subsystems, [subsystem]: status },
    })),

  services: {
    ollama: 'OFFLINE',
    stt: 'OFFLINE',
    tts: 'OFFLINE',
    memory: 'OFFLINE',
    wake_word: 'OFFLINE',
  },
  setServicesStatus: (services) => set({ services }),
  
  wakeWordActive: false,
  setWakeWordActive: (active) => set({ wakeWordActive: active }),

  modelName: 'unknown',
  setModelName: (model) => set({ modelName: model }),

  isSidebarCollapsed: false,
  setSidebarCollapsed: (collapsed) => set({ isSidebarCollapsed: collapsed }),

  currentTool: null,
  setCurrentTool: (tool) => set({ currentTool: tool }),

  activeMission: null,
  setActiveMission: (mission) => set({ activeMission: mission }),
  missionsList: [],
  setMissionsList: (missions) => set({ missionsList: missions }),

  activities: [
    { id: '1', time: new Date().toLocaleTimeString(), label: 'UGI AI Core Initialized', category: 'SYSTEM', status: 'info' },
    { id: '2', time: new Date().toLocaleTimeString(), label: 'Encrypted Memory Vault Connected', category: 'SYSTEM', status: 'success' },
    { id: '3', time: new Date().toLocaleTimeString(), label: 'Guardian Security Active', category: 'SECURITY', status: 'success' },
    { id: '4', time: new Date().toLocaleTimeString(), label: 'Multi-Agent Neural Orchestrator Ready', category: 'AI', status: 'info' }
  ],
  addActivity: (event) =>
    set((state) => ({
      activities: [event, ...state.activities].slice(0, 50),
    })),

  isSettingsOpen: false,
  setSettingsOpen: (open) => set({ isSettingsOpen: open }),
  isTaskDetailOpen: false,
  setTaskDetailOpen: (open) => set({ isTaskDetailOpen: open }),

  currentView: 'command',
  setCurrentView: (view) => set({ currentView: view }),
}));
