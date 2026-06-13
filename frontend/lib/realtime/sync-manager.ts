import { RealTimeEvent } from "./events";

export interface SyncData {
  type: string;
  id: string;
  data: any;
  version: number;
  timestamp: string;
}

export class SyncManager {
  private syncQueue: Map<string, SyncData> = new Map();
  private pendingSyncs: Set<string> = new Set();
  private syncCallbacks: Map<string, Set<(data: SyncData) => void>> = new Map();

  queueSync(type: string, id: string, data: any): void {
    const syncData: SyncData = {
      type,
      id,
      data,
      version: Date.now(),
      timestamp: new Date().toISOString(),
    };

    this.syncQueue.set(`${type}:${id}`, syncData);
    this.processSync(type, id);
  }

  private async processSync(type: string, id: string): Promise<void> {
    const key = `${type}:${id}`;
    
    if (this.pendingSyncs.has(key)) {
      return;
    }

    this.pendingSyncs.add(key);

    try {
      const syncData = this.syncQueue.get(key);
      if (!syncData) {
        return;
      }

      // Notify callbacks
      const callbacks = this.syncCallbacks.get(type);
      if (callbacks) {
        callbacks.forEach((callback) => {
          try {
            callback(syncData);
          } catch (error) {
            console.error("Error in sync callback:", error);
          }
        });
      }

      // Remove from queue after successful sync
      this.syncQueue.delete(key);
    } catch (error) {
      console.error("Error processing sync:", error);
    } finally {
      this.pendingSyncs.delete(key);
    }
  }

  onSync(type: string, callback: (data: SyncData) => void): () => void {
    if (!this.syncCallbacks.has(type)) {
      this.syncCallbacks.set(type, new Set());
    }
    this.syncCallbacks.get(type)!.add(callback);

    // Return unsubscribe function
    return () => {
      this.offSync(type, callback);
    };
  }

  offSync(type: string, callback: (data: SyncData) => void): void {
    const callbacks = this.syncCallbacks.get(type);
    if (callbacks) {
      callbacks.delete(callback);
      if (callbacks.size === 0) {
        this.syncCallbacks.delete(type);
      }
    }
  }

  handleRealTimeEvent(event: RealTimeEvent): void {
    const type = event.type;
    const id = this.extractIdFromEvent(event);

    if (id) {
      this.queueSync(type, id, event.data);
    }
  }

  private extractIdFromEvent(event: RealTimeEvent): string | null {
    const data = event.data as any;
    
    if (data.documentId) return data.documentId;
    if (data.sroId) return data.sroId;
    if (data.agentId) return data.agentId;
    if (data.debateId) return data.debateId;
    if (data.projectId) return data.projectId;
    if (data.userId) return data.userId;
    if (data.activityId) return data.activityId;
    if (data.id) return data.id;

    return null;
  }

  getPendingSyncs(): string[] {
    return Array.from(this.pendingSyncs);
  }

  getSyncQueueSize(): number {
    return this.syncQueue.size;
  }

  clearSyncQueue(): void {
    this.syncQueue.clear();
  }
}

// Singleton instance
let syncManager: SyncManager | null = null;

export const getSyncManager = (): SyncManager => {
  if (!syncManager) {
    syncManager = new SyncManager();
  }
  return syncManager;
};

export const queueSync = (type: string, id: string, data: any): void => {
  getSyncManager().queueSync(type, id, data);
};

export const onSync = (type: string, callback: (data: SyncData) => void): (() => void) => {
  return getSyncManager().onSync(type, callback);
};
