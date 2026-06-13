"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Bot, Play, Pause, Square, Settings, MoreHorizontal } from "lucide-react";

export interface AgentCardProps {
  id: string;
  name: string;
  role: string;
  status: "running" | "stopped" | "paused" | "error";
  uptime: string;
  tasksCompleted: number;
  performance: number;
  onConfigure?: () => void;
  onStart?: () => void;
  onStop?: () => void;
  onPause?: () => void;
}

export function AgentCard({
  id,
  name,
  role,
  status,
  uptime,
  tasksCompleted,
  performance,
  onConfigure,
  onStart,
  onStop,
  onPause,
}: AgentCardProps) {
  const getStatusBadge = () => {
    switch (status) {
      case "running":
        return <Badge variant="success">Running</Badge>;
      case "stopped":
        return <Badge variant="outline">Stopped</Badge>;
      case "paused":
        return <Badge variant="warning">Paused</Badge>;
      case "error":
        return <Badge variant="destructive">Error</Badge>;
      default:
        return <Badge>{status}</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <CardTitle className="text-base">{name}</CardTitle>
              <CardDescription className="text-xs">{role}</CardDescription>
            </div>
          </div>
          {getStatusBadge()}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-2 text-sm">
          <div className="space-y-1">
            <p className="text-muted-foreground">Uptime</p>
            <p className="font-medium">{uptime}</p>
          </div>
          <div className="space-y-1">
            <p className="text-muted-foreground">Tasks</p>
            <p className="font-medium">{tasksCompleted}</p>
          </div>
        </div>
        <div className="space-y-1">
          <div className="flex items-center justify-between text-sm">
            <p className="text-muted-foreground">Performance</p>
            <p className="font-medium">{performance}%</p>
          </div>
          <div className="w-full bg-secondary rounded-full h-2">
            <div
              className="h-2 rounded-full bg-primary"
              style={{ width: `${performance}%` }}
            />
          </div>
        </div>
        <div className="flex items-center gap-2">
          {status === "stopped" && onStart && (
            <Button variant="outline" size="sm" onClick={onStart} className="flex-1">
              <Play className="h-4 w-4 mr-2" />
              Start
            </Button>
          )}
          {status === "running" && onPause && (
            <Button variant="outline" size="sm" onClick={onPause} className="flex-1">
              <Pause className="h-4 w-4 mr-2" />
              Pause
            </Button>
          )}
          {status === "running" && onStop && (
            <Button variant="outline" size="sm" onClick={onStop} className="flex-1">
              <Square className="h-4 w-4 mr-2" />
              Stop
            </Button>
          )}
          {onConfigure && (
            <Button variant="ghost" size="icon" onClick={onConfigure}>
              <Settings className="h-4 w-4" />
            </Button>
          )}
          <Button variant="ghost" size="icon">
            <MoreHorizontal className="h-4 w-4" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
