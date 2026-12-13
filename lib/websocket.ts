import { getAccessToken, WS_BASE_URL } from './api/client';

export type WsMessageHandler = (event: { event: string; [key: string]: unknown }) => void;

export class HuddleWebSocketClient {
  private ws: WebSocket | null = null;
  private path: string;
  private onMessage: WsMessageHandler;
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private closedByUser = false;

  constructor(path: string, onMessage: WsMessageHandler) {
    this.path = path;
    this.onMessage = onMessage;
  }

  connect(): void {
    if (typeof window === 'undefined') return;
    const token = getAccessToken();
    if (!token) return;

    this.closedByUser = false;
    const sep = this.path.includes('?') ? '&' : '?';
    const url = `${WS_BASE_URL}${this.path}${sep}token=${encodeURIComponent(token)}`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      this.heartbeatTimer = setInterval(() => {
        if (this.ws?.readyState === WebSocket.OPEN) {
          this.ws.send(JSON.stringify({ type: 'ping' }));
        }
      }, 25000);
    };

    this.ws.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        if (parsed?.event && parsed.event !== 'PONG') {
          this.onMessage(parsed);
        }
      } catch {
        // Ignore non-JSON frames
      }
    };

    this.ws.onclose = () => {
      this.clearTimers();
      if (!this.closedByUser) {
        this.reconnectTimer = setTimeout(() => this.connect(), 5000);
      }
    };
  }

  send(payload: Record<string, unknown>): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(payload));
    }
  }

  disconnect(): void {
    this.closedByUser = true;
    this.clearTimers();
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  private clearTimers(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }
}
