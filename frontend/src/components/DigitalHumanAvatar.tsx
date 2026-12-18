import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { UGIOrb } from './UGIOrb';
import type { AIState } from '../store/uiStore';
import { BrainCircuit } from 'lucide-react';

interface DigitalHumanAvatarProps {
  aiState: AIState;
  audioLevel?: number;
}

export function DigitalHumanAvatar({ aiState, audioLevel }: DigitalHumanAvatarProps) {
  const [isServerUp, setIsServerUp] = useState<boolean | null>(null);
  const [isIframeLoaded, setIsIframeLoaded] = useState(false);

  // Check if Digital Human Server is running on port 8085
  useEffect(() => {
    const checkServer = async () => {
      try {
        // Fast timeout check
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 2000);
        
        // Use the avatars endpoint or root
        const response = await fetch('http://127.0.0.1:8085/api/avatars', {
          signal: controller.signal,
          mode: 'cors'
        });
        
        clearTimeout(timeoutId);
        
        if (response.ok) {
          setIsServerUp(true);
        } else {
          setIsServerUp(false);
        }
      } catch (error) {
        console.warn('Digital Human server is offline. Falling back to UGIOrb.', error);
        setIsServerUp(false);
      }
    };

    checkServer();
  }, []);

  // Show nothing or a very minimal loader while checking
  if (isServerUp === null) {
    return (
      <div className="relative flex flex-col items-center justify-center w-full h-full text-cyan-400 font-mono text-sm tracking-widest animate-pulse gap-2">
         <BrainCircuit className="w-8 h-8 animate-bounce" />
         INITIATING AVATAR LINK...
      </div>
    );
  }

  // Fallback to UGIOrb if server is offline
  if (isServerUp === false) {
    return <UGIOrb aiState={aiState} audioLevel={audioLevel} />;
  }

  // Render Digital Human Iframe
  // Notice we only hide it based on aiState if needed, but we ALWAYS keep it in the DOM
  // The user says "Apart from that, this shouldn't be visible (hidden)" for IDLE.
  // Wait, does the 3D avatar handle hiding itself when IDLE?
  // Let's check if the avatar is always visible. The user wants the avatar visible during IDLE or not?
  // "IDLE - Avatar uses an existing idle/wait animation."
  // So the Avatar should ALWAYS be visible! Unlike the Orb which hides when IDLE.
  
  return (
    <div className="relative flex items-center justify-center w-full h-full">
      {/* Loading Overlay */}
      {!isIframeLoaded && (
        <div className="absolute inset-0 flex flex-col items-center justify-center z-10 bg-slate-900/40 backdrop-blur-md text-cyan-400 font-mono text-sm tracking-widest animate-pulse gap-2">
           <BrainCircuit className="w-8 h-8 animate-bounce" />
           LOADING VRM ASSETS...
        </div>
      )}

      {/* Iframe */}
      <iframe 
        src="http://127.0.0.1:8085/?widget=1"
        className="w-full h-full border-none bg-transparent"
        allow="autoplay; microphone"
        style={{ pointerEvents: 'none', opacity: isIframeLoaded ? 1 : 0, transition: 'opacity 0.5s ease-in-out' }}
        onLoad={() => setIsIframeLoaded(true)}
      />
    </div>
  );
}
