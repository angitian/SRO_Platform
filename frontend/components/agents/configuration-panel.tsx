"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Save, RotateCcw, Settings } from "lucide-react";

export interface ConfigurationPanelProps {
  agentId?: string;
  onSave?: (config: Record<string, any>) => void;
}

export function ConfigurationPanel({ agentId, onSave }: ConfigurationPanelProps) {
  const [config, setConfig] = useState({
    maxConcurrentTasks: 5,
    timeoutMs: 30000,
    retryAttempts: 3,
    logLevel: "info",
    enableCaching: true,
    cacheTtl: 3600,
  });

  const handleSave = () => {
    onSave?.(config);
  };

  const handleReset = () => {
    setConfig({
      maxConcurrentTasks: 5,
      timeoutMs: 30000,
      retryAttempts: 3,
      logLevel: "info",
      enableCaching: true,
      cacheTtl: 3600,
    });
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Configuration</CardTitle>
        <CardDescription>
          {agentId ? `Configure agent ${agentId}` : "Global agent configuration"}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <label className="text-sm font-medium">Max Concurrent Tasks</label>
          <Input
            type="number"
            value={config.maxConcurrentTasks}
            onChange={(e) =>
              setConfig({ ...config, maxConcurrentTasks: parseInt(e.target.value) || 0 })
            }
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Timeout (ms)</label>
          <Input
            type="number"
            value={config.timeoutMs}
            onChange={(e) =>
              setConfig({ ...config, timeoutMs: parseInt(e.target.value) || 0 })
            }
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Retry Attempts</label>
          <Input
            type="number"
            value={config.retryAttempts}
            onChange={(e) =>
              setConfig({ ...config, retryAttempts: parseInt(e.target.value) || 0 })
            }
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Log Level</label>
          <select
            value={config.logLevel}
            onChange={(e) => setConfig({ ...config, logLevel: e.target.value })}
            className="w-full px-3 py-2 border rounded-md bg-background"
          >
            <option value="debug">Debug</option>
            <option value="info">Info</option>
            <option value="warn">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="caching"
            checked={config.enableCaching}
            onChange={(e) => setConfig({ ...config, enableCaching: e.target.checked })}
            className="w-4 h-4"
          />
          <label htmlFor="caching" className="text-sm">Enable Caching</label>
        </div>
        {config.enableCaching && (
          <div className="space-y-2">
            <label className="text-sm font-medium">Cache TTL (seconds)</label>
            <Input
              type="number"
              value={config.cacheTtl}
              onChange={(e) =>
                setConfig({ ...config, cacheTtl: parseInt(e.target.value) || 0 })
              }
            />
          </div>
        )}
        <div className="flex gap-2">
          <Button onClick={handleSave} className="flex-1">
            <Save className="h-4 w-4 mr-2" />
            Save
          </Button>
          <Button variant="outline" onClick={handleReset}>
            <RotateCcw className="h-4 w-4 mr-2" />
            Reset
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
