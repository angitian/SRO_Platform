"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { GraphCanvas, GraphNode, GraphEdge } from "@/components/graph/graph-canvas";
import { NodeDetails } from "@/components/graph/node-details";
import { EdgeDetails } from "@/components/graph/edge-details";
import { GraphControls } from "@/components/graph/graph-controls";
import { SearchPanel } from "@/components/graph/search-panel";
import { Download, Share2, Route, Network, PieChart } from "lucide-react";

export default function KnowledgeGraphExplorerPage() {
  const [layout, setLayout] = useState<"force-directed" | "hierarchical">("force-directed");
  const [zoom, setZoom] = useState(1);
  const [selectedNode, setSelectedNode] = useState<string>();
  const [searchQuery, setSearchQuery] = useState("");

  const [nodes, setNodes] = useState<GraphNode[]>([
    { id: "1", label: "Linear Equation", x: 300, y: 200, color: "#3b82f6", size: 30, connections: 4 },
    { id: "2", label: "Slope", x: 200, y: 150, color: "#10b981", size: 20, connections: 2 },
    { id: "3", label: "Y-Intercept", x: 400, y: 150, color: "#10b981", size: 20, connections: 2 },
    { id: "4", label: "Domain", x: 150, y: 280, color: "#f59e0b", size: 18, connections: 1 },
    { id: "5", label: "Range", x: 450, y: 280, color: "#f59e0b", size: 18, connections: 1 },
    { id: "6", label: "Function", x: 300, y: 350, color: "#8b5cf6", size: 25, connections: 3 },
    { id: "7", label: "Algebra", x: 500, y: 100, color: "#ef4444", size: 22, connections: 2 },
  ]);

  const [edges, setEdges] = useState<GraphEdge[]>([
    { source: "1", target: "2", label: "has", color: "#94a3b8" },
    { source: "1", target: "3", label: "has", color: "#94a3b8" },
    { source: "1", target: "4", label: "has", color: "#94a3b8" },
    { source: "1", target: "5", label: "has", color: "#94a3b8" },
    { source: "1", target: "6", label: "related_to", color: "#94a3b8" },
    { source: "6", target: "4", label: "requires", color: "#94a3b8" },
    { source: "6", target: "5", label: "requires", color: "#94a3b8" },
    { source: "1", target: "7", label: "part_of", color: "#94a3b8" },
  ]);

  const nodeSuggestions = nodes.map((n) => n.label);

  const selectedNodeData = selectedNode
    ? {
        id: selectedNode,
        label: nodes.find((n) => n.id === selectedNode)?.label || "",
        type: "Concept",
        connections: nodes.find((n) => n.id === selectedNode)?.connections || 0,
        degree: 4,
        betweenness: 0.234,
        pagerank: 0.156,
        cluster: "Algebra",
      }
    : undefined;

  const handleZoomIn = () => setZoom((prev) => Math.min(prev + 0.2, 2));
  const handleZoomOut = () => setZoom((prev) => Math.max(prev - 0.2, 0.5));
  const handleResetZoom = () => setZoom(1);
  const handleExport = () => console.log("Exporting graph");

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Knowledge Graph Explorer</h1>
          <p className="text-muted-foreground">
            Interactive exploration of SRO knowledge graph
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <Share2 className="h-4 w-4 mr-2" />
            Share
          </Button>
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      {/* Graph Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Nodes</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{nodes.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Edges</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{edges.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Density</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">0.32</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Clusters</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">3</p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Left Sidebar */}
        <div className="space-y-4">
          <SearchPanel
            onSearch={setSearchQuery}
            onNodeSelect={(label) => {
              const node = nodes.find((n) => n.label === label);
              if (node) setSelectedNode(node.id);
            }}
            suggestions={nodeSuggestions}
          />

          <GraphControls
            layout={layout}
            onLayoutChange={setLayout}
            onZoomIn={handleZoomIn}
            onZoomOut={handleZoomOut}
            onReset={handleResetZoom}
            onExport={handleExport}
            zoom={zoom}
          />
        </div>

        {/* Main Canvas */}
        <div className="lg:col-span-2">
          <div style={{ transform: `scale(${zoom})`, transformOrigin: "top center" }}>
            <GraphCanvas
              nodes={nodes}
              edges={edges}
              layout={layout}
              selectedNode={selectedNode}
              onNodeClick={setSelectedNode}
            />
          </div>
        </div>

        {/* Right Sidebar */}
        <div className="space-y-4">
          <NodeDetails node={selectedNodeData} />
          <EdgeDetails />
        </div>
      </div>

      {/* Graph Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Clustering Visualization */}
        <Card>
          <CardHeader>
            <CardTitle>Clustering Visualization</CardTitle>
            <CardDescription>Node clusters in the graph</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                <div className="h-4 w-4 rounded-full bg-blue-600" />
                <span className="text-sm">Algebra Concepts</span>
                <Badge variant="outline">5 nodes</Badge>
              </div>
              <div className="flex items-center gap-3">
                <div className="h-4 w-4 rounded-full bg-green-600" />
                <span className="text-sm">Attributes</span>
                <Badge variant="outline">2 nodes</Badge>
              </div>
              <div className="flex items-center gap-3">
                <div className="h-4 w-4 rounded-full bg-purple-600" />
                <span className="text-sm">Functions</span>
                <Badge variant="outline">1 node</Badge>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Path Finding */}
        <Card>
          <CardHeader>
            <CardTitle>Path Finding</CardTitle>
            <CardDescription>Find shortest paths between nodes</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-2">
              <select className="px-3 py-2 border rounded-md bg-background">
                <option>Linear Equation</option>
                <option>Slope</option>
                <option>Function</option>
              </select>
              <select className="px-3 py-2 border rounded-md bg-background">
                <option>Algebra</option>
                <option>Range</option>
                <option>Domain</option>
              </select>
            </div>
            <Button className="w-full">
              <Route className="h-4 w-4 mr-2" />
              Find Path
            </Button>
            <div className="p-3 bg-muted/50 rounded-lg">
              <p className="text-sm font-medium mb-2">Shortest Path:</p>
              <div className="flex items-center gap-2 text-sm flex-wrap">
                <Badge variant="outline">Linear Equation</Badge>
                <span>→</span>
                <Badge variant="outline">Algebra</Badge>
              </div>
              <p className="text-xs text-muted-foreground mt-2">Distance: 1 hop</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Advanced Statistics */}
      <Card>
        <CardHeader>
          <CardTitle>Graph Statistics</CardTitle>
          <CardDescription>Advanced graph metrics and analytics</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Avg Degree</p>
              <p className="text-2xl font-bold">2.29</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Avg Path Length</p>
              <p className="text-2xl font-bold">1.67</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Diameter</p>
              <p className="text-2xl font-bold">3</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Modularity</p>
              <p className="text-2xl font-bold">0.45</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
