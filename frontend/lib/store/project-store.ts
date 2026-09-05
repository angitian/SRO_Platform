import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";
import { Project } from "../api/projects";

interface ProjectState {
  projects: Project[];
  currentProject: Project | null;
  isLoading: boolean;
  error: string | null;
  filter: {
    status?: string;
    school?: string;
    subject?: string;
  };
  fetchProjects: () => Promise<void>;
  fetchProject: (id: string) => Promise<void>;
  createProject: (project: any) => Promise<void>;
  updateProject: (id: string, project: any) => Promise<void>;
  deleteProject: (id: string) => Promise<void>;
  setCurrentProject: (project: Project | null) => void;
  setFilter: (filter: Partial<ProjectState["filter"]>) => void;
  clearError: () => void;
}

export const useProjectStore = create<ProjectState>()(
  devtools(
    (set, get) => ({
      projects: [],
      currentProject: null,
      isLoading: false,
      error: null,
      filter: {},

      fetchProjects: async () => {
        set({ isLoading: true, error: null });
        try {
          const { projectsApi } = await import("../api/projects");
          const projects = (await projectsApi.list(get().filter)) as Project[];
          set({ projects, isLoading: false });
        } catch (error: any) {
          set({
            error: error.message || "Failed to fetch projects",
            isLoading: false,
          });
        }
      },

      fetchProject: async (id: string) => {
        set({ isLoading: true, error: null });
        try {
          const { projectsApi } = await import("../api/projects");
          const project = await projectsApi.getById(id);
          set({ currentProject: project, isLoading: false });
        } catch (error: any) {
          set({
            error: error.message || "Failed to fetch project",
            isLoading: false,
          });
        }
      },

      createProject: async (project: any) => {
        set({ isLoading: true, error: null });
        try {
          const { projectsApi } = await import("../api/projects");
          const newProject = await projectsApi.create(project);
          set((state) => ({
            projects: [...state.projects, newProject],
            currentProject: newProject,
            isLoading: false,
          }));
        } catch (error: any) {
          set({
            error: error.message || "Failed to create project",
            isLoading: false,
          });
        }
      },

      updateProject: async (id: string, project: any) => {
        set({ isLoading: true, error: null });
        try {
          const { projectsApi } = await import("../api/projects");
          const updatedProject = await projectsApi.update(id, project);
          set((state) => ({
            projects: state.projects.map((p) =>
              p.id === id ? updatedProject : p
            ),
            currentProject:
              state.currentProject?.id === id ? updatedProject : state.currentProject,
            isLoading: false,
          }));
        } catch (error: any) {
          set({
            error: error.message || "Failed to update project",
            isLoading: false,
          });
        }
      },

      deleteProject: async (id: string) => {
        set({ isLoading: true, error: null });
        try {
          const { projectsApi } = await import("../api/projects");
          await projectsApi.delete(id);
          set((state) => ({
            projects: state.projects.filter((p) => p.id !== id),
            currentProject:
              state.currentProject?.id === id ? null : state.currentProject,
            isLoading: false,
          }));
        } catch (error: any) {
          set({
            error: error.message || "Failed to delete project",
            isLoading: false,
          });
        }
      },

      setCurrentProject: (project: Project | null) => {
        set({ currentProject: project });
      },

      setFilter: (filter: Partial<ProjectState["filter"]>) => {
        set((state) => ({ filter: { ...state.filter, ...filter } }));
      },

      clearError: () => {
        set({ error: null });
      },
    }),
    { name: "Project Store" }
  )
);

// Selectors for selective subscriptions
export const selectProjects = (state: ProjectState) => state.projects;
export const selectCurrentProject = (state: ProjectState) => state.currentProject;
export const selectProjectFilter = (state: ProjectState) => state.filter;
