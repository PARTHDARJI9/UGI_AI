import { motion, AnimatePresence } from 'framer-motion';
import type { AIState } from '../store/uiStore';

interface UGIOrbProps {
  aiState: AIState;
  audioLevel?: number;
}

export function UGIOrb({ aiState, audioLevel = 0 }: UGIOrbProps) {
  // Hide orb completely if IDLE or OFFLINE
  const isVisible = aiState !== 'IDLE' && aiState !== 'OFFLINE';

  // Base state for animations based on AI state
  let speakScale = 1;
  let animationDuration = 4;
  let speakBorderRadius = ["50%", "50%", "50%"];
  
  if (aiState === 'LISTENING') {
    // Dynamic Siri-like scaling based on microphone audio level
    const audioScale = 1 + (audioLevel * 1.5); // scales up to 2.5x based on volume
    speakScale = audioScale;
    animationDuration = audioLevel > 0.1 ? 0.2 : 2.5; // faster morphing when loud
    speakBorderRadius = audioLevel > 0.1 
      ? ["40%", "60%", "45%", "55%", "40%"] 
      : ["50%", "55%", "45%", "50%"];
  } else if (aiState === 'THINKING' || aiState === 'EXECUTING') {
    speakScale = 1.0;
    animationDuration = 1.5;
  } else if (aiState === 'SPEAKING') {
    // Dynamic scaling based on TTS audio out level
    const audioScale = 1.1 + (audioLevel * 1.2);
    speakScale = audioScale;
    animationDuration = audioLevel > 0.1 ? 0.2 : 0.5;
    speakBorderRadius = ["50%", "40%", "60%", "45%", "55%", "50%"];
  } else if (aiState === 'ERROR' || aiState === 'ALERT') {
    speakScale = 1.1;
    animationDuration = 1;
  }

  // Define colors for the blobs based on state
  const colors = {
    blob1: aiState === 'ERROR' ? '#ef4444' : aiState === 'THINKING' ? '#8b5cf6' : '#ec4899', // pink/red/purple
    blob2: aiState === 'ERROR' ? '#b91c1c' : aiState === 'THINKING' ? '#3b82f6' : '#3b82f6', // blue/dark red
    blob3: aiState === 'ERROR' ? '#f87171' : aiState === 'THINKING' ? '#c084fc' : '#a855f7', // purple/light red
  };

  return (
    <div className="relative flex items-center justify-center w-64 h-64 mx-auto">
      <AnimatePresence>
        {isVisible && (
          <motion.div
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0, opacity: 0, transition: { duration: 0.5, ease: "easeInOut" } }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="relative flex items-center justify-center w-48 h-48"
          >
            {/* Base Glow Background */}
            <motion.div
              animate={{
                scale: aiState === 'SPEAKING' ? [1, 1.3, 0.9, 1.4, 1] : speakScale,
                borderRadius: speakBorderRadius,
              }}
              transition={{
                duration: animationDuration,
                repeat: Infinity,
                repeatType: "mirror",
                ease: "easeInOut"
              }}
              className="absolute w-full h-full rounded-full blur-2xl opacity-60"
              style={{
                background: `linear-gradient(135deg, ${colors.blob1}, ${colors.blob2})`,
              }}
            />

            {/* Blob 1 - Pinkish */}
            <motion.div
              animate={{
                rotate: [0, 360],
                scale: aiState === 'SPEAKING' || aiState === 'LISTENING' 
                  ? [speakScale * 0.9, speakScale * 1.2, speakScale * 0.8, speakScale * 1.1, speakScale * 0.9] 
                  : [1, 1.2, 1],
              }}
              transition={{
                rotate: { duration: 8, repeat: Infinity, ease: "linear" },
                scale: { duration: animationDuration, repeat: Infinity, repeatType: "mirror" }
              }}
              className="absolute w-32 h-32 blur-xl mix-blend-screen opacity-80"
              style={{
                background: colors.blob1,
                borderRadius: "40% 60% 70% 30% / 40% 50% 60% 50%",
                top: '10%',
                left: '10%'
              }}
            />

            {/* Blob 2 - Blueish */}
            <motion.div
              animate={{
                rotate: [360, 0],
                scale: aiState === 'SPEAKING' || aiState === 'LISTENING' 
                  ? [speakScale * 1.1, speakScale * 0.8, speakScale * 1.3, speakScale * 0.9, speakScale * 1.1] 
                  : [1, 1.1, 1],
              }}
              transition={{
                rotate: { duration: 12, repeat: Infinity, ease: "linear" },
                scale: { duration: animationDuration * 1.2, repeat: Infinity, repeatType: "mirror" }
              }}
              className="absolute w-36 h-36 blur-xl mix-blend-screen opacity-80"
              style={{
                background: colors.blob2,
                borderRadius: "60% 40% 30% 70% / 60% 30% 70% 40%",
                bottom: '5%',
                right: '5%'
              }}
            />

            {/* Blob 3 - Purpleish */}
            <motion.div
              animate={{
                rotate: [0, 360],
                scale: aiState === 'SPEAKING' || aiState === 'LISTENING' 
                  ? [speakScale * 0.8, speakScale * 1.3, speakScale * 1.0, speakScale * 1.2, speakScale * 0.8] 
                  : [1, 1.15, 1],
              }}
              transition={{
                rotate: { duration: 10, repeat: Infinity, ease: "linear" },
                scale: { duration: animationDuration * 0.8, repeat: Infinity, repeatType: "mirror" }
              }}
              className="absolute w-28 h-28 blur-xl mix-blend-screen opacity-80"
              style={{
                background: colors.blob3,
                borderRadius: "50% 50% 60% 40% / 40% 60% 50% 50%",
                top: '20%',
                right: '15%'
              }}
            />

            {/* Center Core */}
            <motion.div
              animate={{
                scale: aiState === 'SPEAKING' || aiState === 'LISTENING' 
                  ? [speakScale * 0.9, speakScale * 1.1, speakScale * 0.95, speakScale * 1.05, speakScale * 0.9] 
                  : 1,
              }}
              transition={{
                duration: animationDuration * 0.5,
                repeat: Infinity,
                repeatType: "mirror",
              }}
              className="absolute w-16 h-16 rounded-full bg-white blur-md opacity-30"
            />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
