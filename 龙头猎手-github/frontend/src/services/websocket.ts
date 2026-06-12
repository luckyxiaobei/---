/// <reference lib="dom" />

/**
 * WebSocket服务层
 * 负责与后端实时监控WebSocket通信，分发事件
 */

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || (() => {
  if (typeof window !== "undefined") {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return proto + "//" + window.location.host;
  }
  return "ws://localhost:8000";
})();

type EventHandler = (type: string, data: any) => void;

class IntradayWebSocket {
  private ws: WebSocket | null = null;
  private handlers: Map<string, Set<EventHandler>> = new Map();
  private reconnectTimer: number | null = null;
  private reconnectAttempts = 0;
  private maxReconnect = 10;
  private baseDelay = 1000;
  private intentionalClose = false;
  private stockCache: Map<string, any> = new Map();
  private _connected = false;

  get connected(): boolean {
    return this._connected;
  }

  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) return;
    this.intentionalClose = false;

    try {
      const url = WS_BASE + "/api/intraday/ws";
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        console.log("[WS] connected");
        this._connected = true;
        this.reconnectAttempts = 0;
        this._emit("connection", { status: "connected" });
      };

      this.ws.onmessage = (event: MessageEvent) => {
        try {
          const msg = JSON.parse(event.data);
          this._handleMessage(msg);
        } catch (e) {
          console.error("[WS] parse error:", e);
        }
      };

      this.ws.onclose = () => {
        this._connected = false;
        if (!this.intentionalClose) {
          this._scheduleReconnect();
        }
        this._emit("connection", { status: "disconnected" });
      };

      this.ws.onerror = () => {
        this.ws?.close();
      };
    } catch (e) {
      console.error("[WS] create error:", e);
      this._scheduleReconnect();
    }
  }

  disconnect(): void {
    this.intentionalClose = true;
    this._connected = false;
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.ws?.close();
    this.ws = null;
    this._emit("connection", { status: "disconnected" });
  }

  on(event: string, handler: EventHandler): () => void {
    if (!this.handlers.has(event)) {
      this.handlers.set(event, new Set());
    }
    this.handlers.get(event)!.add(handler);
    return () => {
      this.handlers.get(event)?.delete(handler);
    };
  }

  send(action: string, payload?: Record<string, any>): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      const msg = JSON.stringify({ action: action, ...payload });
      this.ws.send(msg);
    }
  }

  ping(): void {
    this.send("ping");
  }

  getStockCache(): Map<string, any> {
    return this.stockCache;
  }

  private _handleMessage(msg: { type: string; data: any }): void {
    const type = msg.type;
    const data = msg.data;

    if (type === "init" && data?.stocks) {
      this.stockCache.clear();
      for (const stock of data.stocks) {
        this.stockCache.set(stock.code, stock);
      }
    }

    if (type === "stock_update" && data?.code) {
      this.stockCache.set(data.code, data);
    }

    if (type === "alert") {
      this._emit("alert", data);
    }
    if (type === "buy_signal") {
      this._emit("buy_signal", data);
    }

    this._emit(type, data);
  }

  private _emit(event: string, data: any): void {
    this.handlers.get(event)?.forEach((handler) => {
      try {
        handler(event, data);
      } catch (e) {
        console.error("[WS] handler error for " + event + ":", e);
      }
    });
    this.handlers.get("*")?.forEach((handler) => {
      try {
        handler(event, data);
      } catch (e) {
        console.error("[WS] wildcard error:", e);
      }
    });
  }

  private _scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnect) return;
    const delay = this.baseDelay * Math.pow(1.5, this.reconnectAttempts);
    this.reconnectAttempts++;
    console.log("[WS] reconnect in " + Math.round(delay/1000) + "s (attempt " + this.reconnectAttempts + ")");
    this.reconnectTimer = window.setTimeout(() => this.connect(), delay);
  }
}

const intradayWs = new IntradayWebSocket();
export default intradayWs;
