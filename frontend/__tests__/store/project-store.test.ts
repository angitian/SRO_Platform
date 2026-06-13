import { useProjectStore } from "@/lib/store/project-store";

// Mock the projects API
jest.mock("@/lib/api/projects", () => ({
  projectsApi: {
    list: jest.fn(),
    getById: jest.fn(),
    create: jest.fn(),
    update: jest.fn(),
    delete: jest.fn(),
  },
}));

describe("ProjectStore", () => {
  beforeEach(() => {
    // Reset store state before each test
    useProjectStore.setState({
      projects: [],
      currentProject: null,
      isLoading: false,
      error: null,
      filter: {},
    });
    jest.clearAllMocks();
  });

  describe("initial state", () => {
    it("should have correct initial state", () => {
      const state = useProjectStore.getState();
      expect(state.projects).toEqual([]);
      expect(state.currentProject).toBeNull();
      expect(state.isLoading).toBe(false);
      expect(state.error).toBeNull();
      expect(state.filter).toEqual({});
    });
  });

  describe("setCurrentProject", () => {
    it("should set current project", () => {
      const mockProject = { id: "1", name: "Test Project" };
      useProjectStore.getState().setCurrentProject(mockProject);

      const state = useProjectStore.getState();
      expect(state.currentProject).toEqual(mockProject);
    });

    it("should clear current project when set to null", () => {
      useProjectStore.getState().setCurrentProject({ id: "1", name: "Test" });
      useProjectStore.getState().setCurrentProject(null);

      const state = useProjectStore.getState();
      expect(state.currentProject).toBeNull();
    });
  });

  describe("setFilter", () => {
    it("should set filter", () => {
      useProjectStore.getState().setFilter({ status: "active" });

      const state = useProjectStore.getState();
      expect(state.filter).toEqual({ status: "active" });
    });

    it("should merge filter with existing filter", () => {
      useProjectStore.getState().setFilter({ status: "active" });
      useProjectStore.getState().setFilter({ school: "test-school" });

      const state = useProjectStore.getState();
      expect(state.filter).toEqual({ status: "active", school: "test-school" });
    });
  });

  describe("clearError", () => {
    it("should clear error", () => {
      useProjectStore.setState({ error: "Test error" });
      useProjectStore.getState().clearError();

      const state = useProjectStore.getState();
      expect(state.error).toBeNull();
    });
  });

  describe("selectors", () => {
    it("selectProjects should return projects", () => {
      const mockProjects = [{ id: "1", name: "Project 1" }];
      useProjectStore.setState({ projects: mockProjects });

      const projects = useProjectStore.getState().projects;
      expect(projects).toEqual(mockProjects);
    });

    it("selectCurrentProject should return current project", () => {
      const mockProject = { id: "1", name: "Project 1" };
      useProjectStore.setState({ currentProject: mockProject });

      const currentProject = useProjectStore.getState().currentProject;
      expect(currentProject).toEqual(mockProject);
    });

    it("selectProjectFilter should return filter", () => {
      const mockFilter = { status: "active" };
      useProjectStore.setState({ filter: mockFilter });

      const filter = useProjectStore.getState().filter;
      expect(filter).toEqual(mockFilter);
    });
  });
});
