"use client";

import { Badge } from "@/components/ui/badge";
import { Bot, CheckCircle, AlertCircle, Clock } from "lucide-react";

export interface AgentAvatarProps {
  name: string;
  role: string;
  status: "active" | "thinking" | "idle" | "error";
  color?: string;
}

export function AgentAvatar({ name, role, status, color = "#3b82f6" }: AgentAvatarProps) {
  const getStatusIcon = () => {
    switch (status) {
      case "active":
        return <CheckCircle className="h-3 w-3 text-green-600" />;
      case "thinking":
        return <Clock className="h-3 w-3 text-yellow-600 animate-spin" />;
      case "error":
        return <AlertCircle className="h-3 w-3 text-red-600" />;
      default:
        return <Clock className="h-3 w-3 text-muted-foreground" />;
    }
  };

  return (
    <div className="flex flex-col items-center gap-2">
      <div
        className="w-16 h-16 rounded-full flex items-center justify-center relative"
        style={{ backgroundColor: color }}
      >
        <Bot className="h-8 w-8 text-white" />
        <div className="absolute -bottom-1 -right-1 bg-background rounded-full p-1">
          {getStatusIcon()}
        </div>
      </div>
      <div className="text-center">
        <p className="text-sm font-medium">{name}</p>
        <Badge variant="outline" className="text-xs">
          {role}
        </Badge>
      </div>
    </div>
  );
}
