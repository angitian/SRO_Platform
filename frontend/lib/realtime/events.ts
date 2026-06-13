export type RealTimeEvent =
  | { type: "document.uploaded"; data: { documentId: string; name: string; projectId: string } }
  | { type: "document.processed"; data: { documentId: string; sroCount: number; accuracy: number } }
  | { type: "sro.created"; data: { sroId: string; documentId: string; subject: string; relation: string; object: string } }
  | { type: "sro.updated"; data: { sroId: string; changes: Record<string, any> } }
  | { type: "sro.deleted"; data: { sroId: string } }
  | { type: "agent.started"; data: { agentId: string; agentName: string } }
  | { type: "agent.stopped"; data: { agentId: string; agentName: string } }
  | { type: "agent.message"; data: { agentId: string; agentName: string; message: string } }
  | { type: "debate.started"; data: { debateId: string; topic: string; participants: string[] } }
  | { type: "debate.ended"; data: { debateId: string; consensus: number } }
  | { type: "debate.contribution"; data: { debateId: string; agentId: string; agentName: string; content: string } }
  | { type: "notification"; data: { id: string; title: string; message: string; type: "info" | "warning" | "error" | "success" } }
  | { type: "user.joined"; data: { userId: string; userName: string } }
  | { type: "user.left"; data: { userId: string; userName: string } }
  | { type: "user.presence"; data: { userId: string; userName: string; status: "online" | "away" | "offline" } }
  | { type: "project.updated"; data: { projectId: string; changes: Record<string, any> } }
  | { type: "project.deleted"; data: { projectId: string } }
  | { type: "activity.created"; data: { activityId: string; userId: string; action: string; targetId: string; targetType: string } };

export type EventFilter = {
  type?: string | string[];
  userId?: string;
  projectId?: string;
  documentId?: string;
  debateId?: string;
};

export const isEventMatch = (event: RealTimeEvent, filter: EventFilter): boolean => {
  if (filter.type) {
    const types = Array.isArray(filter.type) ? filter.type : [filter.type];
    if (!types.includes(event.type)) {
      return false;
    }
  }

  if (filter.userId && !("userId" in event.data)) {
    return false;
  }

  if (filter.projectId && !("projectId" in event.data)) {
    return false;
  }

  if (filter.documentId && !("documentId" in event.data)) {
    return false;
  }

  return true;
};
