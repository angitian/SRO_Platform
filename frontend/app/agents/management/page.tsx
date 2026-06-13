"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { AgentCard } from "@/components/agents/agent-card";
import { PerformanceMetrics } from "@/components/agents/performance-metrics";
import { HealthMonitor } from "@/components/agents/health-monitor";
import { ConfigurationPanel } from "@/components/agents/configuration-panel";
import { DeploymentWizard } from "@/components/agents/deployment-wizard";
import { Plus, Activity, AlertTriangle, Scale, Wrench, BarChart } from "lucide-react";

export default function AgentManagementPage() {
  const [selectedAgent, setSelectedAgent] = useState<string>();
  const [showDeployment, setShowDeployment] = useState(false);

  const [agents, setAgents] = useState([
    {
      id: "1",
      name: "Extraction Agent A",
      role: "Extraction Specialist",
      status: "running" as const,
      uptime: "2h 45m",
      tasksCompleted: 156,
      performance: 94,
    },
    {
      id: "2",
      name: "Validation Agent B",
      role: "Validation Expert",
      status: "running" as const,
      uptime: "1h 30m",
      tasksCompleted: 98,
      performance: 91,
    },
    {
      id: "3",
      name: "Consensus Agent C",
      role: "Consensus Builder",
      status: "paused" as const,
      uptime: "45m",
      tasksCompleted: 67,
      performance: 88,
    },
    {
      id: "4",
      name: "Quality Agent D",
      role: "Quality Assurer",
      status: "stopped" as const,
      uptime: "0m",
      tasksCompleted: 0,
      performance: 0,
    },
  ]);

  const handleStartAgent = (id: string) => {
    setAgents((prev) =>
      prev.map((agent) =>
        agent.id === id ? { ...agent, status: "running" as const } : agent
      )
    );
  };

  const handleStopAgent = (id: string) => {
    setAgents((prev) =>
      prev.map((agent) =>
        agent.id === id ? { ...agent, status: "stopped" as const } : agent
      )
    );
  };

  const handlePauseAgent = (id: string) => {
    setAgents((prev) =>
      prev.map((agent) =>
        agent.id === id ? { ...agent, status: "paused" as const } : agent
      )
    );
  };

  const handleDeploy = (config: Record<string, any>) => {
    console.log("Deploying agent:", config);
    setShowDeployment(false);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Agent Management</h1>
          <p className="text-muted-foreground">
            Monitor and manage your AI agents
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <Scale className="h-4 w-4 mr-2" />
            Scale Agents
          </Button>
          <Button onClick={() => setShowDeployment(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Deploy Agent
          </Button>
        </div>
      </div>

      {/* Overview Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Agents</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{agents.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Running</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-green-600">
              {agents.filter((a) => a.status === "running").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Paused</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-yellow-600">
              {agents.filter((a) => a.status === "paused").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Stopped</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-red-600">
              {agents.filter((a) => a.status === "stopped").length}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Agent Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {agents.map((agent) => (
          <AgentCard
            key={agent.id}
            {...agent}
            onConfigure={() => setSelectedAgent(agent.id)}
            onStart={() => handleStartAgent(agent.id)}
            onStop={() => handleStopAgent(agent.id)}
            onPause={() => handlePauseAgent(agent.id)}
          />
        ))}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Performance Metrics */}
        <PerformanceMetrics
          avgResponseTime={125}
          successRate={94.5}
          throughput={12.3}
          errorRate={1.2}
          cpuUsage={45}
          memoryUsage={62}
        />

        {/* Health Monitor */}
        <HealthMonitor
          overallHealth="healthy"
          services={[
            { name: "Extraction Service", status: "healthy", lastCheck: "2 min ago" },
            { name: "Validation Service", status: "healthy", lastCheck: "1 min ago" },
            { name: "Consensus Service", status: "warning", lastCheck: "5 min ago" },
            { name: "Quality Service", status: "healthy", lastCheck: "3 min ago" },
          ]}
          alerts={[
            {
              severity: "warning",
              message: "Consensus Service showing elevated response times",
              timestamp: "10 min ago",
            },
          ]}
        />
      </div>

      {/* Configuration Panel */}
      {selectedAgent && (
        <ConfigurationPanel agentId={selectedAgent} onSave={(config) => console.log(config)} />
      )}

      {/* Deployment Wizard */}
      {showDeployment && (
        <DeploymentWizard
          onDeploy={handleDeploy}
        />
      )}

      {/* Agent Lifecycle Management */}
      <Card>
        <CardHeader>
          <CardTitle>Agent Lifecycle Management</CardTitle>
          <CardDescription>Manage agent lifecycle and scaling</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-green-600" />
                <p className="font-medium">Running Agents</p>
              </div>
              <p className="text-sm text-muted-foreground">
                2 agents currently processing tasks
              </p>
              <Button variant="outline" size="sm" className="w-full">
                View Details
              </Button>
            </div>
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
                <p className="font-medium">Paused Agents</p>
              </div>
              <p className="text-sm text-muted-foreground">
                1 agent paused for maintenance
              </p>
              <Button variant="outline" size="sm" className="w-full">
                Resume All
              </Button>
            </div>
            <div className="p-4 bg-muted/50 rounded-lg space-y-2">
              <div className="flex items-center gap-2">
                <Scale className="h-5 w-5 text-blue-600" />
                <p className="font-medium">Auto-Scaling</p>
              </div>
              <p className="text-sm text-muted-foreground">
                Enabled with 2-5 agent range
              </p>
              <Button variant="outline" size="sm" className="w-full">
                Configure
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Troubleshooting Tools */}
      <Card>
        <CardHeader>
          <CardTitle>Troubleshooting Tools</CardTitle>
          <CardDescription>Diagnostic and recovery tools</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Button variant="outline" className="h-auto py-4">
              <Wrench className="h-5 w-5 mr-2" />
              <div className="text-left">
                <p className="font-medium">Run Diagnostics</p>
                <p className="text-xs text-muted-foreground">Check agent health</p>
              </div>
            </Button>
            <Button variant="outline" className="h-auto py-4">
              <Activity className="h-5 w-5 mr-2" />
              <div className="text-left">
                <p className="font-medium">View Logs</p>
                <p className="text-xs text-muted-foreground">Access agent logs</p>
              </div>
            </Button>
            <Button variant="outline" className="h-auto py-4">
              <BarChart className="h-5 w-5 mr-2" />
              <div className="text-left">
                <p className="font-medium">Performance</p>
                <p className="text-xs text-muted-foreground">View metrics</p>
              </div>
            </Button>
            <Button variant="outline" className="h-auto py-4">
              <AlertTriangle className="h-5 w-5 mr-2" />
              <div className="text-left">
                <p className="font-medium">Restart Agent</p>
                <p className="text-xs text-muted-foreground">Force restart</p>
              </div>
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Agent Alert System */}
      <Card>
        <CardHeader>
          <CardTitle>Agent Alerts</CardTitle>
          <CardDescription>Recent alerts and notifications</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-start gap-3 p-3 bg-yellow-50 dark:bg-yellow-950/20 rounded-lg border border-yellow-200 dark:border-yellow-900">
              <AlertTriangle className="h-5 w-5 text-yellow-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <Badge variant="warning">Warning</Badge>
                  <span className="text-sm text-muted-foreground">10 min ago</span>
                </div>
                <p className="text-sm">
                  Consensus Agent C showing elevated memory usage (85%)
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3 p-3 bg-green-50 dark:bg-green-950/20 rounded-lg border border-green-200 dark:border-green-900">
              <Activity className="h-5 w-5 text-green-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <Badge variant="success">Info</Badge>
                  <span className="text-sm text-muted-foreground">30 min ago</span>
                </div>
                <p className="text-sm">
                  Extraction Agent A completed batch processing successfully
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
