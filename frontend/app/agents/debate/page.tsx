"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { DebateStage } from "@/components/debate/debate-stage";
import { ConsensusMeter } from "@/components/debate/consensus-meter";
import { DebateControls } from "@/components/debate/debate-controls";
import { Play, MessageSquare, TrendingUp, Clock, AlertTriangle } from "lucide-react";

export default function DebateViewerPage() {
  const [isRunning, setIsRunning] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [currentRound, setCurrentRound] = useState(1);
  const [totalRounds] = useState(3);

  type AgentStatus = "idle" | "active" | "thinking" | "error";

  const [agents] = useState<{ name: string; role: string; status: AgentStatus; color: string }[]>([
    { name: "Agent A", role: "Extraction Specialist", status: "active", color: "#3b82f6" },
    { name: "Agent B", role: "Validation Expert", status: "thinking", color: "#10b981" },
    { name: "Agent C", role: "Consensus Builder", status: "idle", color: "#f59e0b" },
    { name: "Agent D", role: "Quality Assurer", status: "idle", color: "#8b5cf6" },
  ]);

  const [contributions, setContributions] = useState([
    {
      agentName: "Agent A",
      agentRole: "Extraction Specialist",
      message: "I propose that 'Linear Equation has Slope' with 95% confidence based on the text evidence.",
      timestamp: "10:30:15",
      type: "argument" as const,
      confidence: 0.95,
    },
    {
      agentName: "Agent B",
      agentRole: "Validation Expert",
      message: "I agree with the extraction. The evidence clearly supports this relationship.",
      timestamp: "10:30:18",
      type: "agreement" as const,
      confidence: 0.92,
    },
    {
      agentName: "Agent C",
      agentRole: "Consensus Builder",
      message: "Should we also consider the inverse relationship 'Slope is part of Linear Equation'?",
      timestamp: "10:30:22",
      type: "question" as const,
    },
    {
      agentName: "Agent D",
      agentRole: "Quality Assurer",
      message: "I disagree. The text doesn't explicitly support the inverse relationship.",
      timestamp: "10:30:25",
      type: "disagreement" as const,
      confidence: 0.88,
    },
  ]);

  const [consensusLevel] = useState(75);
  const [agreeingAgents] = useState(3);

  const handleStart = () => {
    setIsRunning(true);
    setIsPaused(false);
  };

  const handlePause = () => {
    setIsPaused(true);
  };

  const handleStop = () => {
    setIsRunning(false);
    setIsPaused(false);
    setCurrentRound(1);
  };

  const handleSkip = () => {
    if (currentRound < totalRounds) {
      setCurrentRound(currentRound + 1);
    }
  };

  const handleReset = () => {
    setCurrentRound(1);
    setIsRunning(false);
    setIsPaused(false);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Debate Viewer</h1>
          <p className="text-muted-foreground">
            Real-time multi-agent debate visualization
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <MessageSquare className="h-4 w-4 mr-2" />
            Export Transcript
          </Button>
          <Button variant="outline">
            <TrendingUp className="h-4 w-4 mr-2" />
            View Analytics
          </Button>
        </div>
      </div>

      {/* Debate Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Contributions</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{contributions.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Active Agents</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{agents.filter((a) => a.status === "active").length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Debate Duration</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">00:45</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Decision Points</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">3</p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Debate Stage */}
        <div className="lg:col-span-2">
          <DebateStage
            agents={agents}
            contributions={contributions}
            currentRound={currentRound}
            totalRounds={totalRounds}
          />
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          <ConsensusMeter
            consensusLevel={consensusLevel}
            totalAgents={agents.length}
            agreeingAgents={agreeingAgents}
            debateRound={currentRound}
          />
          <DebateControls
            isRunning={isRunning}
            isPaused={isPaused}
            currentRound={currentRound}
            totalRounds={totalRounds}
            onStart={handleStart}
            onPause={handlePause}
            onStop={handleStop}
            onSkip={handleSkip}
            onReset={handleReset}
          />
        </div>
      </div>

      {/* Debate Timeline */}
      <Card>
        <CardHeader>
          <CardTitle>Debate Timeline</CardTitle>
          <CardDescription>Chronological view of debate events</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {contributions.map((contribution, index) => (
              <div key={index} className="flex items-start gap-4">
                <div className="flex flex-col items-center">
                  <div className="h-4 w-4 rounded-full bg-primary" />
                  {index < contributions.length - 1 && (
                    <div className="w-0.5 h-full bg-border mt-1" />
                  )}
                </div>
                <div className="flex-1 pb-4">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium">{contribution.agentName}</span>
                    <Badge variant="outline">{contribution.type}</Badge>
                    <span className="text-xs text-muted-foreground">{contribution.timestamp}</span>
                  </div>
                  <p className="text-sm">{contribution.message}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Agent Status Monitoring */}
      <Card>
        <CardHeader>
          <CardTitle>Agent Status Monitoring</CardTitle>
          <CardDescription>Real-time agent status and performance</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {agents.map((agent) => (
              <div key={agent.name} className="p-4 bg-muted/50 rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-medium">{agent.name}</span>
                  <Badge
                    variant={
                      agent.status === "active"
                        ? "success"
                        : agent.status === "thinking"
                        ? "warning"
                        : agent.status === "error"
                        ? "destructive"
                        : "secondary"
                    }
                  >
                    {agent.status}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground">{agent.role}</p>
                <div className="flex items-center gap-2 text-xs">
                  <Clock className="h-3 w-3" />
                  <span>Last active: 2 min ago</span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Argument Tracking */}
      <Card>
        <CardHeader>
          <CardTitle>Argument Tracking</CardTitle>
          <CardDescription>Track arguments and their consensus status</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="p-3 bg-green-50 dark:bg-green-950/20 rounded-lg border border-green-200 dark:border-green-900">
              <div className="flex items-center gap-2 mb-1">
                <AlertTriangle className="h-4 w-4 text-green-600" />
                <span className="text-sm font-medium">Linear Equation has Slope</span>
                <Badge variant="success">Consensus Reached</Badge>
              </div>
              <p className="text-xs text-muted-foreground">
                3/4 agents agree • 95% average confidence
              </p>
            </div>
            <div className="p-3 bg-yellow-50 dark:bg-yellow-950/20 rounded-lg border border-yellow-200 dark:border-yellow-900">
              <div className="flex items-center gap-2 mb-1">
                <AlertTriangle className="h-4 w-4 text-yellow-600" />
                <span className="text-sm font-medium">Slope is part of Linear Equation</span>
                <Badge variant="warning">Under Debate</Badge>
              </div>
              <p className="text-xs text-muted-foreground">
                2/4 agents agree • 78% average confidence
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
