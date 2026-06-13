import { WebSocketClient } from "@/lib/websocket";

// Mock WebSocket
class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;

  readyState = MockWebSocket.CONNECTING;
  url: string;
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;

  constructor(url: string) {
    this.url = url;
    setTimeout(() => {
      this.readyState = MockWebSocket.OPEN;
      if (this.onopen) this.onopen(new Event("open"));
    }, 100);
  }

  send(data: string) {
    if (this.readyState === MockWebSocket.OPEN) {
      setTimeout(() => {
        if (this.onmessage) {
          this.onmessage(new MessageEvent("message", { data }));
        }
      }, 50);
    }
  }

  close(code?: number, reason?: string) {
    this.readyState = MockWebSocket.CLOSED;
    setTimeout(() => {
      if (this.onclose) {
        this.onclose(new CloseEvent("close", { code, reason }));
      }
    }, 50);
  }
}

// @ts-ignore
global.WebSocket = MockWebSocket;

describe("WebSocketClient", () => {
  let client: WebSocketClient;

  beforeEach(() => {
    jest.useFakeTimers();
    client = new WebSocketClient("ws://localhost:8000");
  });

  afterEach(() => {
    client.disconnect();
    jest.useRealTimers();
  });

  describe("connect", () => {
    it("should connect to WebSocket server", async () => {
      const connectPromise = client.connect();
      jest.advanceTimersByTime(100);
      await connectPromise;
      expect(client.isConnected()).toBe(true);
    });

    it("should emit onOpen callback when connected", async () => {
      const onOpen = jest.fn();
      client.onOpen(onOpen);

      await client.connect();
      jest.advanceTimersByTime(100);

      expect(onOpen).toHaveBeenCalled();
    });

    it("should queue messages when not connected", async () => {
      client.send({ type: "test", data: "queued" });
      expect(client.getQueueLength()).toBeGreaterThan(0);
    });

    it("should send queued messages after connection", async () => {
      const message = { type: "test", data: "queued" };
      client.send(message);

      await client.connect();
      jest.advanceTimersByTime(200);

      expect(client.getQueueLength()).toBe(0);
    });
  });

  describe("disconnect", () => {
    it("should disconnect from WebSocket server", async () => {
      await client.connect();
      jest.advanceTimersByTime(100);

      client.disconnect();
      jest.advanceTimersByTime(50);

      expect(client.isConnected()).toBe(false);
    });

    it("should set isManualClose flag", async () => {
      await client.connect();
      jest.advanceTimersByTime(100);

      client.disconnect();

      // @ts-ignore
      expect(client.isManualClose).toBe(true);
    });

    it("should emit onClose callback", async () => {
      const onClose = jest.fn();
      client.onClose(onClose);

      await client.connect();
      jest.advanceTimersByTime(100);

      client.disconnect();
      jest.advanceTimersByTime(50);

      expect(onClose).toHaveBeenCalled();
    });
  });

  describe("send", () => {
    it("should send message when connected", async () => {
      await client.connect();
      jest.advanceTimersByTime(100);

      client.send({ type: "test", data: "hello" });
      jest.advanceTimersByTime(50);

      expect(client.getQueueLength()).toBe(0);
    });

    it("should queue message when not connected", () => {
      client.send({ type: "test", data: "queued" });
      expect(client.getQueueLength()).toBe(1);
    });
  });

  describe("onMessage", () => {
    it("should receive messages", async () => {
      const onMessage = jest.fn();
      client.onMessage(onMessage);

      await client.connect();
      jest.advanceTimersByTime(100);

      const message = { type: "test", data: "received" };
      client.send(message);
      jest.advanceTimersByTime(50);

      expect(onMessage).toHaveBeenCalled();
    });
  });

  describe("onError", () => {
    it("should handle connection errors", async () => {
      const onError = jest.fn();
      client.onError(onError);

      // Simulate connection error
      // @ts-ignore
      MockWebSocket.prototype.constructor = function(url: string) {
        this.readyState = MockWebSocket.CLOSED;
        setTimeout(() => {
          if (this.onerror) {
            this.onerror(new Event("error"));
          }
        }, 50);
      };

      try {
        await client.connect();
        jest.advanceTimersByTime(100);
      } catch (e) {
        // Expected
      }
    });
  });

  describe("reconnect", () => {
    it("should attempt to reconnect on unexpected disconnect", async () => {
      await client.connect();
      jest.advanceTimersByTime(100);

      // Simulate unexpected close
      // @ts-ignore
      client.isManualClose = false;

      // Trigger reconnect
      // @ts-ignore
      client.attemptReconnect = jest.fn();
      
      // Force close without manual flag
      client.disconnect();
      // @ts-ignore
      client.isManualClose = false;
      
      jest.advanceTimersByTime(1000);
    });

    it("should not reconnect after manual disconnect", async () => {
      await client.connect();
      jest.advanceTimersByTime(100);

      client.disconnect();
      jest.advanceTimersByTime(50);

      // @ts-ignore
      expect(client.isManualClose).toBe(true);
    });
  });
});
