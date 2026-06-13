"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ZoomIn, ZoomOut, RotateCcw, Download, Layout, Layers } from "lucide-react";

export interface GraphControlsProps {
  layout: "force-directed" | "hierarchical";
  onLayoutChange: (layout: "force-directed" | "hierarchical") => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onReset: () => void;
  onExport: () => void;
  zoom: number;
}

export function GraphControls({
  layout,
  onLayoutChange,
  onZoomIn,
  onZoomOut,
  onReset,
  onExport,
  zoom,
}: GraphControlsProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Graph Controls</CardTitle>
        <CardDescription>Control graph visualization</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Layout Selection */}
        <div className="space-y-2">
          <p className="text-sm font-medium">Layout</p>
          <div className="flex gap-2">
            <Button
              variant={layout === "force-directed" ? "default" : "outline"}
              size="sm"
              onClick={() => onLayoutChange("force-directed")}
            >
              <Layout className="h-4 w-4 mr-2" />
              Force-Directed
            </Button>
            <Button
              variant={layout === "hierarchical" ? "default" : "outline"}
              size="sm"
              onClick={() => onLayoutChange("hierarchical")}
            >
              <Layers className="h-4 w-4 mr-2" />
              Hierarchical
            </Button>
          </div>
        </div>

        {/* Zoom Controls */}
        <div className="space-y-2">
          <p className="text-sm font-medium">Zoom</p>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="icon" onClick={onZoomOut}>
              <ZoomOut className="h-4 w-4" />
            </Button>
            <Badge variant="outline" className="w-12 justify-center">
              {Math.round(zoom * 100)}%
            </Badge>
            <Button variant="outline" size="icon" onClick={onZoomIn}>
              <ZoomIn className="h-4 w-4" />
            </Button>
            <Button variant="outline" size="icon" onClick={onReset}>
              <RotateCcw className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Export */}
        <div className="space-y-2">
          <p className="text-sm font-medium">Export</p>
          <Button variant="outline" size="sm" onClick={onExport} className="w-full">
            <Download className="h-4 w-4 mr-2" />
            Export Graph
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
