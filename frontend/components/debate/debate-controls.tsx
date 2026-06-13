"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Play, Pause, Square, SkipForward, RotateCcw, Settings } from "lucide-react";

export interface DebateControlsProps {
  isRunning: boolean;
  isPaused: boolean;
  currentRound: number;
  totalRounds: number;
  onStart: () => void;
  onPause: () => void;
  onStop: () => void;
  onSkip: () => void;
  onReset: () => void;
}

export function DebateControls({
  isRunning,
  isPaused,
  currentRound,
  totalRounds,
  onStart,
  onPause,
  onStop,
  onSkip,
  onReset,
}: DebateControlsProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Debate Controls</CardTitle>
        <CardDescription>Control the debate process</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Status */}
        <div className="flex items-center justify-between">
          <Badge variant={isRunning ? "success" : isPaused ? "warning" : "outline"}>
            {isRunning ? "Running" : isPaused ? "Paused" : "Stopped"}
          </Badge>
          <Badge variant="outline">
            Round {currentRound}/{totalRounds}
          </Badge>
        </div>

        {/* Control Buttons */}
        <div className="grid grid-cols-2 gap-2">
          {!isRunning && (
            <Button onClick={onStart} className="col-span-2">
              <Play className="h-4 w-4 mr-2" />
              Start Debate
            </Button>
          )}
          {isRunning && (
            <>
              <Button onClick={onPause} variant="outline">
                <Pause className="h-4 w-4 mr-2" />
                Pause
              </Button>
              <Button onClick={onStop} variant="destructive">
                <Square className="h-4 w-4 mr-2" />
                Stop
              </Button>
            </>
          )}
          {isPaused && (
            <>
              <Button onClick={onStart} className="col-span-2">
                <Play className="h-4 w-4 mr-2" />
                Resume
              </Button>
            </>
          )}
          <Button onClick={onSkip} variant="outline" disabled={!isRunning}>
            <SkipForward className="h-4 w-4 mr-2" />
            Skip Round
          </Button>
          <Button onClick={onReset} variant="outline">
            <RotateCcw className="h-4 w-4 mr-2" />
            Reset
          </Button>
        </div>

        {/* Settings */}
        <Button variant="outline" className="w-full">
          <Settings className="h-4 w-4 mr-2" />
          Configure Debate
        </Button>
      </CardContent>
    </Card>
  );
}
