import { useUIStore } from "@/lib/store/ui-store";

describe("UIStore", () => {
  beforeEach(() => {
    useUIStore.setState({
      sidebarOpen: true,
      theme: "light",
      language: "th",
      notifications: [],
    });
  });

  describe("initial state", () => {
    it("should have correct initial state", () => {
      const state = useUIStore.getState();
      expect(state.sidebarOpen).toBe(true);
      expect(state.theme).toBe("light");
      expect(state.language).toBe("th");
      expect(state.notifications).toEqual([]);
    });
  });

  describe("toggleSidebar", () => {
    it("should toggle sidebar state", () => {
      useUIStore.getState().toggleSidebar();
      expect(useUIStore.getState().sidebarOpen).toBe(false);

      useUIStore.getState().toggleSidebar();
      expect(useUIStore.getState().sidebarOpen).toBe(true);
    });
  });

  describe("setTheme", () => {
    it("should set theme", () => {
      useUIStore.getState().setTheme("dark");
      expect(useUIStore.getState().theme).toBe("dark");
    });
  });

  describe("setLanguage", () => {
    it("should set language", () => {
      useUIStore.getState().setLanguage("en");
      expect(useUIStore.getState().language).toBe("en");
    });
  });

  describe("addNotification", () => {
    it("should add notification", () => {
      const notification = { id: "1", message: "Test", type: "info" };
      useUIStore.getState().addNotification(notification);

      const state = useUIStore.getState();
      expect(state.notifications).toHaveLength(1);
      expect(state.notifications[0]).toEqual(notification);
    });
  });

  describe("removeNotification", () => {
    it("should remove notification by id", () => {
      const notification1 = { id: "1", message: "Test1", type: "info" };
      const notification2 = { id: "2", message: "Test2", type: "info" };
      useUIStore.getState().addNotification(notification1);
      useUIStore.getState().addNotification(notification2);

      useUIStore.getState().removeNotification("1");

      const state = useUIStore.getState();
      expect(state.notifications).toHaveLength(1);
      expect(state.notifications[0].id).toBe("2");
    });
  });

  describe("clearNotifications", () => {
    it("should clear all notifications", () => {
      useUIStore.getState().addNotification({ id: "1", message: "Test", type: "info" });
      useUIStore.getState().addNotification({ id: "2", message: "Test", type: "info" });

      useUIStore.getState().clearNotifications();

      const state = useUIStore.getState();
      expect(state.notifications).toHaveLength(0);
    });
  });
});
