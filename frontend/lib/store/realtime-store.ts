import { create } from "zustand";
import { devtools } from "zustand/middleware";
import { Notification } from "../realtime/notification-system";
import { Presence } from "../realtime/presence-tracker";

interface RealtimeState {
  isConnected: boolean;
  notifications: Notification[];
  presences: Map<string, Presence>;
  unreadCount: number;
  onlineUsers: number;
  lastSync: string | null;
  setIsConnected: (connected: boolean) => void;
  addNotification: (notification: Omit<Notification, "id" | "timestamp" | "read">) => void;
  markNotificationAsRead: (id: string) => void;
  markAllNotificationsAsRead: () => void;
  removeNotification: (id: string) => void;
  clearAllNotifications: () => void;
  updatePresence: (presence: Partial<Presence> & { userId: string }) => void;
  removePresence: (userId: string) => void;
  setLastSync: (timestamp: string) => void;
  clearPresences: () => void;
}

export const useRealtimeStore = create<RealtimeState>()(
  devtools(
    (set, get) => ({
      isConnected: false,
      notifications: [],
      presences: new Map(),
      unreadCount: 0,
      onlineUsers: 0,
      lastSync: null,

      setIsConnected: (connected: boolean) => {
        set({ isConnected: connected });
      },

      addNotification: (notification: Omit<Notification, "id" | "timestamp" | "read">) => {
        const id = `notif_${Date.now()}_${Math.random()}`;
        const fullNotification: Notification = {
          ...notification,
          id,
          timestamp: new Date().toISOString(),
          read: false,
        };
        set((state) => ({
          notifications: [fullNotification, ...state.notifications],
          unreadCount: state.unreadCount + 1,
        }));
      },

      markNotificationAsRead: (id: string) => {
        set((state) => ({
          notifications: state.notifications.map((n) =>
            n.id === id ? { ...n, read: true } : n
          ),
          unreadCount: Math.max(0, state.unreadCount - 1),
        }));
      },

      markAllNotificationsAsRead: () => {
        set((state) => ({
          notifications: state.notifications.map((n) => ({ ...n, read: true })),
          unreadCount: 0,
        }));
      },

      removeNotification: (id: string) => {
        set((state) => {
          const notification = state.notifications.find((n) => n.id === id);
          return {
            notifications: state.notifications.filter((n) => n.id !== id),
            unreadCount: notification && !notification.read
              ? state.unreadCount - 1
              : state.unreadCount,
          };
        });
      },

      clearAllNotifications: () => {
        set({ notifications: [], unreadCount: 0 });
      },

      updatePresence: (presence: Partial<Presence> & { userId: string }) => {
        set((state) => {
          const newPresences = new Map(state.presences);
          const userId = presence.userId;
          const existing = newPresences.get(userId);

          const updatedPresence: Presence = {
            userId: userId,
            userName: presence.userName || existing?.userName || "",
            status: presence.status || existing?.status || "offline",
            lastSeen: presence.lastSeen || new Date().toISOString(),
            currentProject: presence.currentProject || existing?.currentProject,
            currentDocument: presence.currentDocument || existing?.currentDocument,
          };

          newPresences.set(userId, updatedPresence);

          const onlineCount = Array.from(newPresences.values()).filter(
            (p) => p.status === "online"
          ).length;

          return {
            presences: newPresences,
            onlineUsers: onlineCount,
          };
        });
      },

      removePresence: (userId: string) => {
        set((state) => {
          const newPresences = new Map(state.presences);
          const removed = newPresences.get(userId);
          newPresences.delete(userId);

          const onlineCount = Array.from(newPresences.values()).filter(
            (p) => p.status === "online"
          ).length;

          return {
            presences: newPresences,
            onlineUsers: onlineCount,
          };
        });
      },

      setLastSync: (timestamp: string) => {
        set({ lastSync: timestamp });
      },

      clearPresences: () => {
        set({ presences: new Map(), onlineUsers: 0 });
      },
    }),
    { name: "Realtime Store" }
  )
);

// Selectors for selective subscriptions
export const selectIsConnected = (state: RealtimeState) => state.isConnected;
export const selectNotifications = (state: RealtimeState) => state.notifications;
export const selectUnreadCount = (state: RealtimeState) => state.unreadCount;
export const selectOnlineUsers = (state: RealtimeState) => state.onlineUsers;
export const selectPresences = (state: RealtimeState) => state.presences;
