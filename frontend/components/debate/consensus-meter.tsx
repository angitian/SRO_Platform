"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ProgressBar } from "@/components/upload/progress-bar";
import { Badge } from "@/components/ui/badge";

export interface ConsensusMeterProps {
  consensusLevel: number;
  totalAgents: number;
  agreeingAgents: number;
  debateRound: number;
}

export function ConsensusMeter({
  consensusLevel,
  totalAgents,
  agreeingAgents,
  debateRound,
}: ConsensusMeterProps) {
  const getConsensusColor = () => {
    if (consensusLevel >= 80) return "bg-green-600";
    if (consensusLevel >= 50) return "bg-yellow-600";
    return "bg-red-600";
  };

  const getConsensusBadge = () => {
    if (consensusLevel >= 80) return <Badge variant="success">High Consensus</Badge>;
    if (consensusLevel >= 50) return <Badge variant="warning">Medium Consensus</Badge>;
    return <Badge variant="destructive">Low Consensus</Badge>;
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Consensus Level</CardTitle>
        <CardDescription>Agreement among agents</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="text-center">
          <p className="text-4xl font-bold">{consensusLevel.toFixed(0)}%</p>
          {getConsensusBadge()}
        </div>
        <ProgressBar progress={consensusLevel} color={getConsensusColor()} />
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="text-center">
            <p className="text-muted-foreground">Agreeing</p>
            <p className="font-bold">{agreeingAgents}/{totalAgents}</p>
          </div>
          <div className="text-center">
            <p className="text-muted-foreground">Round</p>
            <p className="font-bold">{debateRound}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
