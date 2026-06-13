import { RealTimeEvent } from "./events";

export interface Notification {
  id: string;
  title: string;
  message: string;
  type: "info" | "warning" | "error" | "success";
  timestamp: string;
  read: boolean;
  action?: {
    label: string;
    callback: () => void;
  };
}

export class NotificationSystem {
  private notifications: Map<string, Notification> = new Map();
  private notificationCallbacks: Set<(notifications: Notification[]) => void> = new Set();
  private notificationCounter = 0;

  addNotification(notification: Omit<Notification, "id" | "timestamp" | "read">): string {
    const id = `notif_${this.notificationCounter++}`;
    const fullNotification: Notification = {
      ...notification,
      id,
      timestamp: new Date().toISOString(),
      read: false,
    };

    this.notifications.set(id, fullNotification);
    this.notifyCallbacks();

    return id;
  }

  markAsRead(id: string): void {
    const notification = this.notifications.get(id);
    if (notification) {
      notification.read = true;
      this.notifyCallbacks();
    }
  }

  markAllAsRead(): void {
    this.notifications.forEach((notification) => {
      notification.read = true;
    });
    this.notifyCallbacks();
  }

  removeNotification(id: string): void {
    this.notifications.delete(id);
    this.notifyCallbacks();
  }

  clearAll(): void {
    this.notifications.clear();
    this.notifyCallbacks();
  }

  getNotifications(): Notification[] {
    return Array.from(this.notifications.values()).sort(
      (a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
    );
  }

  getUnreadCount(): number {
    return Array.from(this.notifications.values()).filter((n) => !n.read).length;
  }

  onNotificationsChange(callback: (notifications: Notification[]) => void): () => void {
    this.notificationCallbacks.add(callback);

    // Return unsubscribe function
    return () => {
      this.notificationCallbacks.delete(callback);
    };
  }

  private notifyCallbacks(): void {
    const notifications = this.getNotifications();
    this.notificationCallbacks.forEach((callback) => {
      try {
        callback(notifications);
      } catch (error) {
        console.error("Error in notification callback:", error);
      }
    });
  }

  handleRealTimeEvent(event: RealTimeEvent): void {
    if (event.type === "notification") {
      const data = event.data as any;
      this.addNotification({
        title: data.title,
        message: data.message,
        type: data.type,
      });
    }
  }
}

// Singleton instance
let notificationSystem: NotificationSystem | null = null;

export const getNotificationSystem = (): NotificationSystem => {
  if (!notificationSystem) {
    notificationSystem = new NotificationSystem();
  }
  return notificationSystem;
};

// Convenience functions
export const addNotification = (
  notification: Omit<Notification, "id" | "timestamp" | "read">
): string => {
  return getNotificationSystem().addNotification(notification);
};

export const markNotificationAsRead = (id: string): void => {
  getNotificationSystem().markAsRead(id);
};

export const markAllNotificationsAsRead = (): void => {
  getNotificationSystem().markAllAsRead();
};

export const removeNotification = (id: string): void => {
  getNotificationSystem().removeNotification(id);
};

export const clearAllNotifications = (): void => {
  getNotificationSystem().clearAll();
};

export const getNotifications = (): Notification[] => {
  return getNotificationSystem().getNotifications();
};

export const getUnreadNotificationCount = (): number => {
  return getNotificationSystem().getUnreadCount();
};

export const onNotificationsChange = (
  callback: (notifications: Notification[]) => void
): (() => void) => {
  return getNotificationSystem().onNotificationsChange(callback);
};
