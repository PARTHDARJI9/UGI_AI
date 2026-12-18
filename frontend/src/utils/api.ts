export function getApiBaseUrl(): string {
  if (typeof window === 'undefined') return 'http://127.0.0.1:5000';
  const { protocol, hostname, port } = window.location;
  if (port === '3000') {
    return `${protocol}//${hostname || '127.0.0.1'}:5000`;
  }
  if (!port || port === '80' || port === '443') {
    return `${protocol}//${hostname || '127.0.0.1'}`;
  }
  return `${protocol}//${hostname || '127.0.0.1'}:${port}`;
}

export function getWsUrl(path: string = '/admin/ws'): string {
  if (typeof window === 'undefined') return 'ws://127.0.0.1:5000/admin/ws';
  const { protocol, hostname, port } = window.location;
  const wsProtocol = protocol === 'https:' ? 'wss:' : 'ws:';
  const wsPort = port === '3000' ? '5000' : (port || '5000');
  const host = hostname === 'localhost' ? '127.0.0.1' : (hostname || '127.0.0.1');
  return `${wsProtocol}//${host}:${wsPort}${path.startsWith('/') ? '' : '/'}${path}`;
}

export async function safeFetch(path: string, options?: RequestInit): Promise<Response> {
  const baseUrl = getApiBaseUrl();
  const url = path.startsWith('http') ? path : `${baseUrl}${path.startsWith('/') ? '' : '/'}${path}`;
  try {
    const res = await fetch(url, options);
    return res;
  } catch (err: any) {
    console.warn(`[SafeFetch] Request to ${url} failed safely:`, err);
    // Return empty mock response to prevent uncaught Promise rejection
    return new Response(JSON.stringify({ status: 'error', message: 'Backend unavailable' }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    });
  }
}
