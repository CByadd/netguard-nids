import { useEffect, useRef, useState } from "react";

export interface WsEvent {
  type: string;
  data: Record<string, unknown>;
}

/** Connects to the backend's event feed and exposes the most recent
 * message. Reconnects automatically on close — the dashboard shouldn't
 * need a page refresh just because a dev server restarted. */
export function useWebSocket(path: string) {
  const [lastEvent, setLastEvent] = useState<WsEvent | null>(null);
  const [connected, setConnected] = useState(false);
  const retryRef = useRef<ReturnType<typeof setTimeout>>();

  useEffect(() => {
    let socket: WebSocket;
    let cancelled = false;

    function connect() {
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      socket = new WebSocket(`${protocol}//${window.location.host}${path}`);

      socket.onopen = () => setConnected(true);
      socket.onclose = () => {
        setConnected(false);
        if (!cancelled) retryRef.current = setTimeout(connect, 3000);
      };
      socket.onmessage = (event) => {
        try {
          setLastEvent(JSON.parse(event.data));
        } catch {
          // ignore malformed frames
        }
      };
    }

    connect();
    return () => {
      cancelled = true;
      clearTimeout(retryRef.current);
      socket?.close();
    };
  }, [path]);

  return { lastEvent, connected };
}
