import { getWebSocketClient, WebSocketMessage } from "../websocket";
import { RealTimeEvent, EventFilter, isEventMatch } from "./events";

export type SubscriptionCallback = (event: RealTimeEvent) => void;

export class SubscriptionManager {
  private subscriptions: Map<string, {
    callback: SubscriptionCallback;
    filter: EventFilter;
    unsubscribe: () => void;
  }> = new Map();
  private subscriptionCounter = 0;

  subscribe(
    eventType: string | string[],
    callback: SubscriptionCallback,
    filter: EventFilter = {}
  ): string {
    const subscriptionId = `sub_${this.subscriptionCounter++}`;
    
    const wrappedCallback = (message: WebSocketMessage) => {
      try {
        const event = message.data as RealTimeEvent;
        if (isEventMatch(event, filter)) {
          callback(event);
        }
      } catch (error) {
        console.error("Error in subscription callback:", error);
      }
    };

    const unsubscribe = getWebSocketClient().on(eventType as string, wrappedCallback);

    this.subscriptions.set(subscriptionId, {
      callback,
      filter,
      unsubscribe,
    });

    return subscriptionId;
  }

  unsubscribe(subscriptionId: string): void {
    const subscription = this.subscriptions.get(subscriptionId);
    if (subscription) {
      subscription.unsubscribe();
      this.subscriptions.delete(subscriptionId);
    }
  }

  unsubscribeAll(): void {
    this.subscriptions.forEach((subscription) => {
      subscription.unsubscribe();
    });
    this.subscriptions.clear();
  }

  getActiveSubscriptions(): string[] {
    return Array.from(this.subscriptions.keys());
  }
}

// Singleton instance
let subscriptionManager: SubscriptionManager | null = null;

export const getSubscriptionManager = (): SubscriptionManager => {
  if (!subscriptionManager) {
    subscriptionManager = new SubscriptionManager();
  }
  return subscriptionManager;
};

// Convenience functions
export const subscribeToDocuments = (
  callback: (event: RealTimeEvent) => void,
  projectId?: string
): string => {
  return getSubscriptionManager().subscribe(
    ["document.uploaded", "document.processed"],
    callback,
    { projectId }
  );
};

export const subscribeToSROs = (
  callback: (event: RealTimeEvent) => void,
  documentId?: string
): string => {
  return getSubscriptionManager().subscribe(
    ["sro.created", "sro.updated", "sro.deleted"],
    callback,
    { documentId }
  );
};

export const subscribeToAgents = (
  callback: (event: RealTimeEvent) => void
): string => {
  return getSubscriptionManager().subscribe(
    ["agent.started", "agent.stopped", "agent.message"],
    callback
  );
};

export const subscribeToDebates = (
  callback: (event: RealTimeEvent) => void,
  debateId?: string
): string => {
  return getSubscriptionManager().subscribe(
    ["debate.started", "debate.ended", "debate.contribution"],
    callback,
    { debateId: debateId ? debateId : undefined }
  );
};

export const subscribeToNotifications = (
  callback: (event: RealTimeEvent) => void
): string => {
  return getSubscriptionManager().subscribe(
    "notification",
    callback
  );
};

export const subscribeToPresence = (
  callback: (event: RealTimeEvent) => void
): string => {
  return getSubscriptionManager().subscribe(
    ["user.joined", "user.left", "user.presence"],
    callback
  );
};

export const subscribeToProjects = (
  callback: (event: RealTimeEvent) => void,
  projectId?: string
): string => {
  return getSubscriptionManager().subscribe(
    ["project.updated", "project.deleted"],
    callback,
    { projectId }
  );
};

export const unsubscribe = (subscriptionId: string): void => {
  getSubscriptionManager().unsubscribe(subscriptionId);
};

export const unsubscribeAll = (): void => {
  getSubscriptionManager().unsubscribeAll();
};
