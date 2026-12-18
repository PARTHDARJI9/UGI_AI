import { useEffect, useRef, useState } from 'react';
import { getWsUrl } from '../utils/api';

export interface ProcessInfo {
  name: string;
  mem: number;
  pid: number;
  cpu?: number;
}

export interface SystemMetrics {
  cpu: number;
  ram: number;
  disk: number;
  network_sent: number;
  network_recv: number;
  battery: number;
  is_plugged: boolean;
  threads: number;
  active_tasks: number;
  top_processes: ProcessInfo[];
  cpuHistory: number[];
  ramHistory: number[];
  netSentHistory: number[];
  netRecvHistory: number[];
}

const defaultMetrics: SystemMetrics = {
  cpu: 0,
  ram: 0,
  disk: 0,
  network_sent: 0,
  network_recv: 0,
  battery: 100,
  is_plugged: true,
  threads: 0,
  active_tasks: 0,
  top_processes: [],
  cpuHistory: new Array(30).fill(0),
  ramHistory: new Array(30).fill(0),
  netSentHistory: new Array(30).fill(0),
  netRecvHistory: new Array(30).fill(0),
};

export function useSystemMetrics() {
  const [metrics, setMetrics] = useState<SystemMetrics>(defaultMetrics);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimeout: ReturnType<typeof setTimeout>;
    let isUnmounted = false;

    function connect() {
      if (isUnmounted) return;
      try {
        const wsUrl = getWsUrl('/admin/ws');
        ws = new WebSocket(wsUrl);
        wsRef.current = ws;

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'stats') {
              setMetrics((prev) => {
                const cpuVal = data.cpu || 0;
                const ramVal = data.ram || 0;
                const sentVal = Math.round((data.network_sent || 0) / 1024);
                const recvVal = Math.round((data.network_recv || 0) / 1024);

                return {
                  ...data,
                  cpuHistory: [...prev.cpuHistory.slice(1), cpuVal],
                  ramHistory: [...prev.ramHistory.slice(1), ramVal],
                  netSentHistory: [...prev.netSentHistory.slice(1), sentVal],
                  netRecvHistory: [...prev.netRecvHistory.slice(1), recvVal],
                };
              });
            }
          } catch (_) {}
        };

        ws.onclose = () => {
          if (!isUnmounted) {
            reconnectTimeout = setTimeout(connect, 3000);
          }
        };

        ws.onerror = () => {
          ws?.close();
        };
      } catch (_) {
        if (!isUnmounted) {
          reconnectTimeout = setTimeout(connect, 4000);
        }
      }
    }

    connect();
    return () => {
      isUnmounted = true;
      ws?.close();
      clearTimeout(reconnectTimeout);
    };
  }, []);

  return metrics;
}
