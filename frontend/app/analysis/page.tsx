"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Loader2, Filter, Download, CheckCircle, FileText, Zap, Network, Wrench, ArrowRight } from "lucide-react";
import { apiFetch } from "@/lib/api/client";
import Link from "next/link";

interface SRO {
  id: string;
  subject: string;
  relationship_type: string;
  object: string;
  context: string | null;
  confidence: number;
  subject_type: string;
  object_type: string;
  document_id: string;
  document_name?: string;
  plugin_type: string;
}

export default function AnalysisPage() {
  const [sros, setSros] = useState<SRO[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterPlugin, setFilterPlugin] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    loadSROs();
  }, []);

  const loadSROs = async () => {
    setLoading(true);
    try {
      // For now, we'll load SROs from all documents
      // In a real implementation, this would be a dedicated API endpoint
      const data = await apiFetch<{ items: SRO[] }>("/sros?size=100");
      setSros(data.items || []);
    } catch (error) {
      console.error("Failed to load SROs:", error);
      // Use empty array on error
      setSros([]);
    } finally {
      setLoading(false);
    }
  };

  const filteredSROs = sros.filter((sro) => {
    const matchesPlugin = filterPlugin === "all" || sro.plugin_type === filterPlugin;
    const matchesSearch =
      searchQuery === "" ||
      sro.subject.toLowerCase().includes(searchQuery.toLowerCase()) ||
      sro.object.toLowerCase().includes(searchQuery.toLowerCase()) ||
      sro.relationship_type.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesPlugin && matchesSearch;
  });

  const pluginTypes = Array.from(new Set(sros.map((sro) => sro.plugin_type)));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Analysis Results</h2>
        <p className="text-muted-foreground">Cross-document SRO extraction results</p>
      </div>

      {/* Quick Navigation */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link href="/analysis/sro">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-green-50 dark:bg-green-950/60">
                <Network className="h-5 w-5 text-green-600 dark:text-green-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">SRO Visualization</p>
                <p className="text-xs text-muted-foreground">Interactive SRO triples view</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
        <Link href="/analysis/knowledge-graph">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-blue-50 dark:bg-blue-950/60">
                <Network className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Knowledge Graph</p>
                <p className="text-xs text-muted-foreground">Entity relationship graph</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
        <Link href="/analysis/tools">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-orange-50 dark:bg-orange-950/60">
                <Wrench className="h-5 w-5 text-orange-600 dark:text-orange-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Analysis Tools</p>
                <p className="text-xs text-muted-foreground">Advanced analysis utilities</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Filter className="h-4 w-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-4">
            <div className="flex-1">
              <Input
                placeholder="Search SROs..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">Plugin:</span>
              <select
                value={filterPlugin}
                onChange={(e) => setFilterPlugin(e.target.value)}
                className="px-3 py-2 border rounded-md bg-background text-sm"
              >
                <option value="all">All Plugins</option>
                {pluginTypes.map((plugin) => (
                  <option key={plugin} value={plugin} className="capitalize">
                    {plugin}
                  </option>
                ))}
              </select>
            </div>
            <Button variant="outline" onClick={loadSROs}>
              <Loader2 className="h-4 w-4 mr-2" />
              Refresh
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* SRO Table */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>SRO Triples</CardTitle>
              <CardDescription>
                Showing {filteredSROs.length} of {sros.length} SROs
              </CardDescription>
            </div>
            <Button variant="outline" size="sm">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : filteredSROs.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <FileText className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>No SROs found matching your filters.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {filteredSROs.map((sro) => (
                <div key={sro.id} className="flex items-center gap-3 p-4 border rounded-lg hover:bg-muted/50">
                  <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap mb-1">
                      <span className="font-medium text-blue-600 dark:text-blue-400">{sro.subject}</span>
                      <span className="text-muted-foreground">{sro.relationship_type}</span>
                      <span className="font-medium text-purple-600 dark:text-purple-400">{sro.object}</span>
                    </div>
                    {sro.context && (
                      <p className="text-sm text-muted-foreground truncate">{sro.context}</p>
                    )}
                    <div className="flex items-center gap-2 mt-1">
                      <Badge variant="outline" className="text-xs">
                        {(sro.confidence * 100).toFixed(0)}% confidence
                      </Badge>
                      <Badge variant="secondary" className="text-xs capitalize">
                        <Zap className="h-3 w-3 mr-1" />
                        {sro.plugin_type}
                      </Badge>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

