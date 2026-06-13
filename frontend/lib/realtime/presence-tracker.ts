export interface Presence {
  userId: string;
  userName: string;
  status: "online" | "away" | "offline";
  lastSeen: string;
  currentProject?: string;
  currentDocument?: string;
}

export class PresenceTracker {
  private presences: Map<string, Presence> = new Map();
  private presenceCallbacks: Set<(presences: Map<string, Presence>) => void> = new Set();
  private ownUserId: string | null = null;
  private heartbeatInterval: NodeJS.Timeout | null = null;

  setOwnUserId(userId: string): void {
    this.ownUserId = userId;
  }

  updatePresence(presence: Partial<Presence> & { userId: string }): void {
    const userId = presence.userId;
    const existing = this.presences.get(userId);

    const updatedPresence: Presence = {
      userId: userId,
      userName: presence.userName || existing?.userName || "",
      status: presence.status || existing?.status || "offline",
      lastSeen: presence.lastSeen || new Date().toISOString(),
      currentProject: presence.currentProject || existing?.currentProject,
      currentDocument: presence.currentDocument || existing?.currentDocument,
    };

    this.presences.set(userId, updatedPresence);
    this.notifyCallbacks();
  }

  removePresence(userId: string): void {
    this.presences.delete(userId);
    this.notifyCallbacks();
  }

  getPresence(userId: string): Presence | undefined {
    return this.presences.get(userId);
  }

  getAllPresences(): Map<string, Presence> {
    return new Map(this.presences);
  }

  getOnlineUsers(): Presence[] {
    return Array.from(this.presences.values()).filter((p) => p.status === "online");
  }

  getUsersInProject(projectId: string): Presence[] {
    return Array.from(this.presences.values()).filter((p) => p.currentProject === projectId);
  }

  getUsersInDocument(documentId: string): Presence[] {
    return Array.from(this.presences.values()).filter((p) => p.currentDocument === documentId);
  }

  onPresenceChange(callback: (presences: Map<string, Presence>) => void): () => void {
    this.presenceCallbacks.add(callback);

    // Return unsubscribe function
    return () => {
      this.presenceCallbacks.delete(callback);
    };
  }

  private notifyCallbacks(): void {
    this.presenceCallbacks.forEach((callback) => {
      try {
        callback(new Map(this.presences));
      } catch (error) {
        console.error("Error in presence callback:", error);
      }
    });
  }

  startHeartbeat(interval: number = 30000): void {
    this.stopHeartbeat();

    this.heartbeatInterval = setInterval(() => {
      if (this.ownUserId) {
        this.updatePresence({
          userId: this.ownUserId,
          status: "online",
          lastSeen: new Date().toISOString(),
        });
      }
    }, interval);
  }

  stopHeartbeat(): void {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
      this.heartbeatInterval = null;
    }
  }

  setOffline(): void {
    if (this.ownUserId) {
      this.updatePresence({
        userId: this.ownUserId,
        status: "offline",
        lastSeen: new Date().toISOString(),
      });
    }
  }

  cleanup(): void {
    this.stopHeartbeat();
    if (this.ownUserId) {
      this.removePresence(this.ownUserId);
    }
    this.presenceCallbacks.clear();
  }
}

// Singleton instance
let presenceTracker: PresenceTracker | null = null;

export const getPresenceTracker = (): PresenceTracker => {
  if (!presenceTracker) {
    presenceTracker = new PresenceTracker();
  }
  return presenceTracker;
};

// Convenience functions
export const setOwnUserId = (userId: string): void => {
  getPresenceTracker().setOwnUserId(userId);
};

export const updatePresence = (presence: Partial<Presence> & { userId: string }): void => {
  getPresenceTracker().updatePresence(presence);
};

export const removePresence = (userId: string): void => {
  getPresenceTracker().removePresence(userId);
};

export const getPresence = (userId: string): Presence | undefined => {
  return getPresenceTracker().getPresence(userId);
};

export const getAllPresences = (): Map<string, Presence> => {
  return getPresenceTracker().getAllPresences();
};

export const getOnlineUsers = (): Presence[] => {
  return getPresenceTracker().getOnlineUsers();
};

export const getUsersInProject = (projectId: string): Presence[] => {
  return getPresenceTracker().getUsersInProject(projectId);
};

export const getUsersInDocument = (documentId: string): Presence[] => {
  return getPresenceTracker().getUsersInDocument(documentId);
};

export const onPresenceChange = (
  callback: (presences: Map<string, Presence>) => void
): (() => void) => {
  return getPresenceTracker().onPresenceChange(callback);
};

export const startHeartbeat = (interval?: number): void => {
  getPresenceTracker().startHeartbeat(interval);
};

export const stopHeartbeat = (): void => {
  getPresenceTracker().stopHeartbeat();
};

export const setOffline = (): void => {
  getPresenceTracker().setOffline();
};
