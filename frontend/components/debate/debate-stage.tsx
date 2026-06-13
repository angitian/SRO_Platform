"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { AgentAvatar } from "./agent-avatar";
import { ContributionCard } from "./contribution-card";
import { Badge } from "@/components/ui/badge";

export interface DebateStageProps {
  agents: {
    name: string;
    role: string;
    status: "active" | "thinking" | "idle" | "error";
    color: string;
  }[];
  contributions: {
    agentName: string;
    agentRole: string;
    message: string;
    timestamp: string;
    type: "argument" | "question" | "agreement" | "disagreement";
    confidence?: number;
  }[];
  currentRound: number;
  totalRounds: number;
}

export function DebateStage({ agents, contributions, currentRound, totalRounds }: DebateStageProps) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Debate Stage</CardTitle>
            <CardDescription>Real-time agent debate</CardDescription>
          </div>
          <Badge variant="outline">
            Round {currentRound}/{totalRounds}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Agents */}
        <div className="flex justify-around">
          {agents.map((agent) => (
            <AgentAvatar
              key={agent.name}
              name={agent.name}
              role={agent.role}
              status={agent.status}
              color={agent.color}
            />
          ))}
        </div>

        {/* Contributions */}
        <div className="space-y-3 max-h-96 overflow-y-auto">
          {contributions.map((contribution, index) => (
            <ContributionCard key={index} {...contribution} />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
