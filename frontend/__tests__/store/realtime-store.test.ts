import { useRealtimeStore } from "@/lib/store/realtime-store";

describe("RealtimeStore", () => {
  beforeEach(() => {
    useRealtimeStore.setState({
      isConnected: false,
      messages: [],
      activeUsers: [],
      typingUsers: [],
    });
  });

  describe("initial state", () => {
    it("should have correct initial state", () => {
      const state = useRealtimeStore.getState();
      expect(state.isConnected).toBe(false);
      expect(state.messages).toEqual([]);
      expect(state.activeUsers).toEqual([]);
      expect(state.typingUsers).toEqual([]);
    });
  });

  describe("setConnection", () => {
    it("should set connection status", () => {
      useRealtimeStore.getState().setConnection(true);
      expect(useRealtimeStore.getState().isConnected).toBe(true);

      useRealtimeStore.getState().setConnection(false);
      expect(useRealtimeStore.getState().isConnected).toBe(false);
    });
  });

  describe("addMessage", () => {
    it("should add message", () => {
      const message = { id: "1", content: "Hello", userId: "user1" };
      useRealtimeStore.getState().addMessage(message);

      const state = useRealtimeStore.getState();
      expect(state.messages).toHaveLength(1);
      expect(state.messages[0]).toEqual(message);
    });
  });

  describe("setActiveUsers", () => {
    it("should set active users", () => {
      const users = [{ id: "1", name: "User1" }, { id: "2", name: "User2" }];
      useRealtimeStore.getState().setActiveUsers(users);

      const state = useRealtimeStore.getState();
      expect(state.activeUsers).toEqual(users);
    });
  });

  describe("addTypingUser", () => {
    it("should add typing user", () => {
      useRealtimeStore.getState().addTypingUser("user1");
      expect(useRealtimeStore.getState().typingUsers).toContain("user1");
    });

    it("should not add duplicate typing user", () => {
      useRealtimeStore.getState().addTypingUser("user1");
      useRealtimeStore.getState().addTypingUser("user1");
      expect(useRealtimeStore.getState().typingUsers).toHaveLength(1);
    });
  });

  describe("removeTypingUser", () => {
    it("should remove typing user", () => {
      useRealtimeStore.getState().addTypingUser("user1");
      useRealtimeStore.getState().removeTypingUser("user1");
      expect(useRealtimeStore.getState().typingUsers).not.toContain("user1");
    });
  });

  describe("clearMessages", () => {
    it("should clear all messages", () => {
      useRealtimeStore.getState().addMessage({ id: "1", content: "Hello", userId: "user1" });
      useRealtimeStore.getState().addMessage({ id: "2", content: "World", userId: "user2" });

      useRealtimeStore.getState().clearMessages();

      const state = useRealtimeStore.getState();
      expect(state.messages).toHaveLength(0);
    });
  });
});
