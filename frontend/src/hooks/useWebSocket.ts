import { useEffect, useRef } from 'react';
import { useUIStore } from '../store/uiStore';

const WS_URL = 'ws://127.0.0.1:5000/admin/ws';

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const { setAIState, setLastMessage } = useUIStore();

  useEffect(() => {
    function connect() {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setAIState('IDLE');
        console.log('[WS] Connected to UGI Backend');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'ai_state') {
            setAIState(data.state);
            if (data.message) setLastMessage(data.message);
          }
          if (data.type === 'message') {
            setLastMessage(data.text);
          }
        } catch (_) {
          // non-JSON frame, ignore
        }
      };

      ws.onclose = () => {
        setAIState('OFFLINE');
        // Auto-reconnect after 3 seconds
        setTimeout(connect, 3000);
      };

      ws.onerror = () => {
        ws.close();
      };
    }

    connect();
    return () => {
      wsRef.current?.close();
    };
  }, []);

  return wsRef;
}
