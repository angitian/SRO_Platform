"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Heart, Activity, AlertCircle, CheckCircle2 } from "lucide-react";

export interface HealthMonitorProps {
  overallHealth: "healthy" | "warning" | "critical";
  services: {
    name: string;
    status: "healthy" | "warning" | "critical";
    lastCheck: string;
  }[];
  alerts: {
    severity: "info" | "warning" | "critical";
    message: string;
    timestamp: string;
  }[];
}

export function HealthMonitor({ overallHealth, services, alerts }: HealthMonitorProps) {
  const getHealthBadge = (health: string) => {
    switch (health) {
      case "healthy":
        return <Badge variant="success">Healthy</Badge>;
      case "warning":
        return <Badge variant="warning">Warning</Badge>;
      case "critical":
        return <Badge variant="destructive">Critical</Badge>;
      default:
        return <Badge>{health}</Badge>;
    }
  };

  const getHealthIcon = (health: string) => {
    switch (health) {
      case "healthy":
        return <CheckCircle2 className="h-4 w-4 text-green-600" />;
      case "warning":
        return <AlertCircle className="h-4 w-4 text-yellow-600" />;
      case "critical":
        return <AlertCircle className="h-4 w-4 text-red-600" />;
      default:
        return <Activity className="h-4 w-4" />;
    }
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Health Monitor</CardTitle>
            <CardDescription>Agent and service health status</CardDescription>
          </div>
          {getHealthBadge(overallHealth)}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Services */}
        <div className="space-y-2">
          <p className="text-sm font-medium">Services</p>
          <div className="space-y-2">
            {services.map((service) => (
              <div
                key={service.name}
                className="flex items-center justify-between p-2 bg-muted/50 rounded-lg"
              >
                <div className="flex items-center gap-2">
                  {getHealthIcon(service.status)}
                  <span className="text-sm">{service.name}</span>
                </div>
                <div className="flex items-center gap-2">
                  {getHealthBadge(service.status)}
                  <span className="text-xs text-muted-foreground">{service.lastCheck}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Alerts */}
        {alerts.length > 0 && (
          <div className="space-y-2">
            <p className="text-sm font-medium">Recent Alerts</p>
            <div className="space-y-2">
              {alerts.map((alert) => (
                <div
                  key={alert.timestamp}
                  className={`p-3 rounded-lg border ${
                    alert.severity === "critical"
                      ? "bg-red-50 dark:bg-red-950/20 border-red-200 dark:border-red-900"
                      : alert.severity === "warning"
                      ? "bg-yellow-50 dark:bg-yellow-950/20 border-yellow-200 dark:border-yellow-900"
                      : "bg-blue-50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-900"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <Heart className="h-4 w-4 mt-0.5" />
                    <div className="flex-1">
                      <p className="text-sm font-medium">{alert.message}</p>
                      <p className="text-xs text-muted-foreground">{alert.timestamp}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
