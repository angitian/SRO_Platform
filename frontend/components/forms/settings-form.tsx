"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

interface SettingsFormProps {
  onSubmit: (data: SettingsFormData) => void;
  initialData?: Partial<SettingsFormData>;
}

export interface SettingsFormData {
  apiUrl: string;
  wsUrl: string;
  maxConcurrentDebates: number;
  defaultRounds: number;
  tokenBudget: number;
  enableAutoScaling: boolean;
  enableCircuitBreaker: boolean;
}

export function SettingsForm({ onSubmit, initialData }: SettingsFormProps) {
  const [formData, setFormData] = useState<SettingsFormData>({
    apiUrl: initialData?.apiUrl || "http://localhost:8000",
    wsUrl: initialData?.wsUrl || "ws://localhost:8000",
    maxConcurrentDebates: initialData?.maxConcurrentDebates || 5,
    defaultRounds: initialData?.defaultRounds || 3,
    tokenBudget: initialData?.tokenBudget || 4000000,
    enableAutoScaling: initialData?.enableAutoScaling ?? true,
    enableCircuitBreaker: initialData?.enableCircuitBreaker ?? true,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <Card className="w-full max-w-2xl">
      <CardHeader>
        <CardTitle>System Settings</CardTitle>
        <CardDescription>Configure system behavior and API connections</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* API Configuration */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">API Configuration</h3>
            <div>
              <label className="text-sm font-medium mb-1 block">API URL</label>
              <Input
                value={formData.apiUrl}
                onChange={(e) => setFormData({ ...formData, apiUrl: e.target.value })}
                placeholder="http://localhost:8000"
              />
            </div>
            <div>
              <label className="text-sm font-medium mb-1 block">WebSocket URL</label>
              <Input
                value={formData.wsUrl}
                onChange={(e) => setFormData({ ...formData, wsUrl: e.target.value })}
                placeholder="ws://localhost:8000"
              />
            </div>
          </div>

          {/* Debate Configuration */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Debate Configuration</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-medium mb-1 block">Max Concurrent Debates</label>
                <Input
                  type="number"
                  value={formData.maxConcurrentDebates}
                  onChange={(e) =>
                    setFormData({ ...formData, maxConcurrentDebates: parseInt(e.target.value) })
                  }
                />
              </div>
              <div>
                <label className="text-sm font-medium mb-1 block">Default Rounds</label>
                <Input
                  type="number"
                  value={formData.defaultRounds}
                  onChange={(e) =>
                    setFormData({ ...formData, defaultRounds: parseInt(e.target.value) })
                  }
                />
              </div>
            </div>
          </div>

          {/* Token Configuration */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Token Configuration</h3>
            <div>
              <label className="text-sm font-medium mb-1 block">Token Budget (TPM)</label>
              <Input
                type="number"
                value={formData.tokenBudget}
                onChange={(e) =>
                  setFormData({ ...formData, tokenBudget: parseInt(e.target.value) })
                }
              />
            </div>
          </div>

          {/* System Features */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">System Features</h3>
            <div className="space-y-3">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.enableAutoScaling}
                  onChange={(e) =>
                    setFormData({ ...formData, enableAutoScaling: e.target.checked })
                  }
                  className="w-4 h-4"
                />
                <span className="text-sm">Enable Auto-Scaling</span>
              </label>
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.enableCircuitBreaker}
                  onChange={(e) =>
                    setFormData({ ...formData, enableCircuitBreaker: e.target.checked })
                  }
                  className="w-4 h-4"
                />
                <span className="text-sm">Enable Circuit Breaker</span>
              </label>
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-4">
            <Button type="submit">Save Settings</Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
