"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Download, FileText, BarChart, PieChart } from "lucide-react";

export interface ReportConfig {
  title: string;
  includeMetrics: boolean;
  includeVisualizations: boolean;
  includePatterns: boolean;
  includeComparisons: boolean;
  format: "pdf" | "html" | "json";
}

export function ReportGenerator() {
  const [config, setConfig] = useState<ReportConfig>({
    title: "SRO Analysis Report",
    includeMetrics: true,
    includeVisualizations: true,
    includePatterns: true,
    includeComparisons: false,
    format: "pdf",
  });

  const handleGenerate = () => {
    console.log("Generating report:", config);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Report Generator</CardTitle>
        <CardDescription>Generate comprehensive SRO analysis reports</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Report Title */}
        <div className="space-y-2">
          <label className="text-sm font-medium">Report Title</label>
          <Input
            value={config.title}
            onChange={(e) => setConfig({ ...config, title: e.target.value })}
          />
        </div>

        {/* Report Sections */}
        <div className="space-y-3">
          <p className="text-sm font-medium">Include Sections</p>
          <div className="space-y-2">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={config.includeMetrics}
                onChange={(e) =>
                  setConfig({ ...config, includeMetrics: e.target.checked })
                }
                className="w-4 h-4"
              />
              <span className="text-sm">Quality Metrics</span>
              <BarChart className="h-4 w-4 text-muted-foreground" />
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={config.includeVisualizations}
                onChange={(e) =>
                  setConfig({ ...config, includeVisualizations: e.target.checked })
                }
                className="w-4 h-4"
              />
              <span className="text-sm">Visualizations</span>
              <PieChart className="h-4 w-4 text-muted-foreground" />
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={config.includePatterns}
                onChange={(e) =>
                  setConfig({ ...config, includePatterns: e.target.checked })
                }
                className="w-4 h-4"
              />
              <span className="text-sm">Pattern Analysis</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={config.includeComparisons}
                onChange={(e) =>
                  setConfig({ ...config, includeComparisons: e.target.checked })
                }
                className="w-4 h-4"
              />
              <span className="text-sm">Document Comparisons</span>
            </label>
          </div>
        </div>

        {/* Output Format */}
        <div className="space-y-2">
          <p className="text-sm font-medium">Output Format</p>
          <div className="flex gap-2">
            <Button
              variant={config.format === "pdf" ? "default" : "outline"}
              size="sm"
              onClick={() => setConfig({ ...config, format: "pdf" })}
            >
              <FileText className="h-4 w-4 mr-2" />
              PDF
            </Button>
            <Button
              variant={config.format === "html" ? "default" : "outline"}
              size="sm"
              onClick={() => setConfig({ ...config, format: "html" })}
            >
              HTML
            </Button>
            <Button
              variant={config.format === "json" ? "default" : "outline"}
              size="sm"
              onClick={() => setConfig({ ...config, format: "json" })}
            >
              JSON
            </Button>
          </div>
        </div>

        {/* Generate Button */}
        <Button onClick={handleGenerate} className="w-full">
          <Download className="h-4 w-4 mr-2" />
          Generate Report
        </Button>

        {/* Preview */}
        <div className="pt-4 border-t">
          <p className="text-sm font-medium mb-2">Report Preview</p>
          <div className="p-4 bg-muted/50 rounded-lg space-y-2">
            <p className="text-sm font-medium">{config.title}</p>
            <div className="flex flex-wrap gap-1">
              {config.includeMetrics && <Badge variant="outline">Metrics</Badge>}
              {config.includeVisualizations && (
                <Badge variant="outline">Visualizations</Badge>
              )}
              {config.includePatterns && <Badge variant="outline">Patterns</Badge>}
              {config.includeComparisons && (
                <Badge variant="outline">Comparisons</Badge>
              )}
            </div>
            <p className="text-xs text-muted-foreground">
              Format: {config.format.toUpperCase()}
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
