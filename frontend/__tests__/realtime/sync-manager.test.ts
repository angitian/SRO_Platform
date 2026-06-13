import { SyncManager } from "@/lib/realtime/sync-manager";

describe("SyncManager", () => {
  let syncManager: SyncManager;

  beforeEach(() => {
    syncManager = new SyncManager();
  });

  afterEach(() => {
    syncManager.disconnect();
  });

  describe("queue", () => {
    it("should queue operations", () => {
      const operation = { type: "create", data: { id: "1" } };
      syncManager.queue(operation);

      expect(syncManager.getQueueLength()).toBe(1);
    });

    it("should process queue when connected", async () => {
      const operation = { type: "create", data: { id: "1" } };
      syncManager.queue(operation);

      await syncManager.connect();
      // Wait for queue processing
      await new Promise(resolve => setTimeout(resolve, 100));

      expect(syncManager.getQueueLength()).toBe(0);
    });
  });

  describe("connect and disconnect", () => {
    it("should connect", async () => {
      await syncManager.connect();
      expect(syncManager.isConnected()).toBe(true);
    });

    it("should disconnect", async () => {
      await syncManager.connect();
      syncManager.disconnect();
      expect(syncManager.isConnected()).toBe(false);
    });
  });

  describe("callbacks", () => {
    it("should call onSync callback", () => {
      const onSync = jest.fn();
      syncManager.onSync(onSync);

      const operation = { type: "create", data: { id: "1" } };
      syncManager.queue(operation);

      expect(onSync).toHaveBeenCalled();
    });

    it("should call onError callback", () => {
      const onError = jest.fn();
      syncManager.onError(onError);

      syncManager.triggerError(new Error("Test error"));

      expect(onSync).toHaveBeenCalled();
    });
  });
});
