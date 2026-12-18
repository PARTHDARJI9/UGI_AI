import { motion } from 'framer-motion';
import type { AIState } from '../store/uiStore';

export function VoiceWaveform({ aiState, audioLevel = 0 }: { aiState: AIState; audioLevel?: number }) {
  const barCount = 36;
  const isVoiceActive = aiState === 'LISTENING' || aiState === 'SPEAKING';
  const isThinking = aiState === 'THINKING' || aiState === 'EXECUTING';

  const barColor =
    aiState === 'LISTENING'
      ? '#3b82f6'
      : aiState === 'SPEAKING'
      ? '#10b981'
      : aiState === 'THINKING'
      ? '#8b5cf6'
      : aiState === 'EXECUTING'
      ? '#f59e0b'
      : aiState === 'ALERT'
      ? '#ef4444'
      : '#06b6d4';

  return (
    <div className="flex items-center justify-center gap-[3px] h-6 px-4 py-1 rounded-xl bg-white/[0.02] border border-white/5 overflow-hidden">
      {[...Array(barCount)].map((_, i) => {
        const centerDistance = Math.abs(i - barCount / 2) / (barCount / 2);
        const heightMultiplier = Math.cos(centerDistance * (Math.PI / 2));

        let baseHeight = 3;
        if (isVoiceActive) {
          baseHeight = Math.max(4, Math.min(22, 6 + (audioLevel > 0 ? audioLevel * 18 : Math.sin(i + Date.now() * 0.005) * 8 + 8) * heightMultiplier));
        } else if (isThinking) {
          baseHeight = Math.max(3, 4 + Math.sin(i * 0.4) * 6 * heightMultiplier);
        }

        return (
          <motion.div
            key={i}
            className="w-[3px] rounded-full"
            style={{ background: barColor }}
            animate={{
              height: isVoiceActive
                ? [baseHeight * 0.6, baseHeight * 1.3, baseHeight * 0.8]
                : isThinking
                ? [3, baseHeight, 3]
                : [2, 3, 2],
              opacity: isVoiceActive ? [0.6, 1, 0.7] : isThinking ? [0.4, 0.8, 0.4] : 0.25,
            }}
            transition={{
              duration: isVoiceActive ? 0.3 + (i % 5) * 0.05 : isThinking ? 0.8 : 2,
              repeat: Infinity,
              ease: 'easeInOut',
              delay: (i % 6) * 0.04,
            }}
          />
        );
      })}
    </div>
  );
}
