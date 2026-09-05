"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Rocket, CheckCircle, ArrowRight, ArrowLeft } from "lucide-react";

export interface DeploymentWizardProps {
  onDeploy?: (config: Record<string, any>) => void;
}

export function DeploymentWizard({ onDeploy }: DeploymentWizardProps) {
  const [step, setStep] = useState(1);
  const [config, setConfig] = useState({
    agentType: "extraction",
    agentName: "",
    instanceCount: 1,
    region: "us-east-1",
    resources: {
      cpu: "2",
      memory: "4GB",
    },
  });

  const steps = [
    { title: "Select Agent Type", description: "Choose the type of agent to deploy" },
    { title: "Configure Instance", description: "Set up instance parameters" },
    { title: "Review & Deploy", description: "Review configuration and deploy" },
  ];

  const handleNext = () => {
    if (step < steps.length) setStep(step + 1);
  };

  const handleBack = () => {
    if (step > 1) setStep(step - 1);
  };

  const handleDeploy = () => {
    onDeploy?.(config);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Deploy New Agent</CardTitle>
        <CardDescription>Deployment wizard for new agent instances</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Progress Steps */}
        <div className="flex items-center justify-between">
          {steps.map((s, index) => (
            <div key={index} className="flex items-center">
              <div
                className={`flex items-center justify-center h-8 w-8 rounded-full ${
                  step > index + 1
                    ? "bg-green-600 text-white"
                    : step === index + 1
                    ? "bg-primary text-white"
                    : "bg-secondary text-muted-foreground"
                }`}
              >
                {step > index + 1 ? <CheckCircle className="h-4 w-4" /> : index + 1}
              </div>
              {index < steps.length - 1 && (
                <div
                  className={`w-16 h-0.5 ${
                    step > index + 1 ? "bg-green-600" : "bg-border"
                  }`}
                />
              )}
            </div>
          ))}
        </div>

        {/* Step Content */}
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <Badge variant="outline">Step {step}/{steps.length}</Badge>
            <p className="text-sm text-muted-foreground">{steps[step - 1]?.description}</p>
          </div>

          {step === 1 && (
            <div className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Agent Type</label>
                <select
                  value={config.agentType}
                  onChange={(e) => setConfig({ ...config, agentType: e.target.value })}
                  className="w-full px-3 py-2 border rounded-md bg-background"
                >
                  <option value="extraction">Extraction Agent</option>
                  <option value="validation">Validation Agent</option>
                  <option value="consensus">Consensus Agent</option>
                  <option value="quality">Quality Assurance Agent</option>
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Agent Name</label>
                <Input
                  value={config.agentName}
                  onChange={(e) => setConfig({ ...config, agentName: e.target.value })}
                  placeholder="Enter agent name"
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Instance Count</label>
                <Input
                  type="number"
                  value={config.instanceCount}
                  onChange={(e) =>
                    setConfig({ ...config, instanceCount: parseInt(e.target.value) || 1 })
                  }
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Region</label>
                <select
                  value={config.region}
                  onChange={(e) => setConfig({ ...config, region: e.target.value })}
                  className="w-full px-3 py-2 border rounded-md bg-background"
                >
                  <option value="us-east-1">US East (N. Virginia)</option>
                  <option value="us-west-2">US West (Oregon)</option>
                  <option value="eu-west-1">Europe (Ireland)</option>
                  <option value="ap-southeast-1">Asia Pacific (Singapore)</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">CPU</label>
                  <select
                    value={config.resources.cpu}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        resources: { ...config.resources, cpu: e.target.value },
                      })
                    }
                    className="w-full px-3 py-2 border rounded-md bg-background"
                  >
                    <option value="1">1 vCPU</option>
                    <option value="2">2 vCPU</option>
                    <option value="4">4 vCPU</option>
                    <option value="8">8 vCPU</option>
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Memory</label>
                  <select
                    value={config.resources.memory}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        resources: { ...config.resources, memory: e.target.value },
                      })
                    }
                    className="w-full px-3 py-2 border rounded-md bg-background"
                  >
                    <option value="2GB">2 GB</option>
                    <option value="4GB">4 GB</option>
                    <option value="8GB">8 GB</option>
                    <option value="16GB">16 GB</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-3">
              <div className="p-4 bg-muted/50 rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Agent Type</span>
                  <Badge variant="outline">{config.agentType}</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Agent Name</span>
                  <span className="text-sm font-medium">{config.agentName || "N/A"}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Instances</span>
                  <span className="text-sm font-medium">{config.instanceCount}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Region</span>
                  <span className="text-sm font-medium">{config.region}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">CPU</span>
                  <span className="text-sm font-medium">{config.resources.cpu} vCPU</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Memory</span>
                  <span className="text-sm font-medium">{config.resources.memory}</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Navigation */}
        <div className="flex items-center justify-between">
          <Button variant="outline" onClick={handleBack} disabled={step === 1}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          {step === steps.length ? (
            <Button onClick={handleDeploy}>
              <Rocket className="h-4 w-4 mr-2" />
              Deploy
            </Button>
          ) : (
            <Button onClick={handleNext}>
              Next
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
