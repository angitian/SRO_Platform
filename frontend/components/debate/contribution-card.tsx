"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Clock, MessageSquare, CheckCircle } from "lucide-react";

export interface ContributionCardProps {
  agentName: string;
  agentRole: string;
  message: string;
  timestamp: string;
  type: "argument" | "question" | "agreement" | "disagreement";
  confidence?: number;
}

export function ContributionCard({
  agentName,
  agentRole,
  message,
  timestamp,
  type,
  confidence,
}: ContributionCardProps) {
  const getTypeBadge = () => {
    switch (type) {
      case "argument":
        return <Badge variant="default">Argument</Badge>;
      case "question":
        return <Badge variant="secondary">Question</Badge>;
      case "agreement":
        return <Badge variant="success">Agreement</Badge>;
      case "disagreement":
        return <Badge variant="destructive">Disagreement</Badge>;
      default:
        return <Badge>{type}</Badge>;
    }
  };

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base">{agentName}</CardTitle>
            <CardDescription className="text-xs">{agentRole}</CardDescription>
          </div>
          {getTypeBadge()}
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        <p className="text-sm">{message}</p>
        <div className="flex items-center gap-3 text-xs text-muted-foreground">
          <div className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            <span>{timestamp}</span>
          </div>
          {confidence !== undefined && (
            <div className="flex items-center gap-1">
              <CheckCircle className="h-3 w-3" />
              <span>{(confidence * 100).toFixed(0)}% confidence</span>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
