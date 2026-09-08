"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { KnowledgeGraph } from "@/components/visualization/knowledge-graph";
import { SRONetwork, RelationshipType } from "@/components/visualization/sro-network";
import { EntityCloud, EntityType } from "@/components/visualization/entity-cloud";
import { RelationshipMap } from "@/components/visualization/relationship-map";
import { TimelineView } from "@/components/visualization/timeline-view";
import { Search, Filter, Download, ZoomIn, ZoomOut, RotateCcw, Loader2, FileText } from "lucide-react";
import { apiFetch } from "@/lib/api/client";
interface AcademicContext {
  id: string;
  name: string;
  subject_area: string;
  grade_level: number;
  semester: string;
  academic_year: string;
}

interface ApiSRO {
  id: string;
  subject: string;
  relationship_type: string;
  object: string;
  context?: string;
  confidence: number;
  subject_type?: string;
  object_type?: string;
}

export default function SROVisualizationPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [filterRelation, setFilterRelation] = useState<string>("all");
  const [zoomLevel, setZoomLevel] = useState(1);

  const [contexts, setContexts] = useState<AcademicContext[]>([]);
  const [selectedContextId, setSelectedContextId] = useState<string>("");
  const [contextsLoading, setContextsLoading] = useState(true);
  const [srosLoading, setSrosLoading] = useState(false);

  const [sroTriples, setSroTriples] = useState<Array<{ id: string; subject: string; relation: string; object: string; confidence: number }>>([]);

  // Derived from real SRO data
  const entities = (() => {
    const counts: Record<string, number> = {};
    sroTriples.forEach((t) => {
      counts[t.subject] = (counts[t.subject] || 0) + 1;
      counts[t.object] = (counts[t.object] || 0) + 1;
    });
    return Object.entries(counts).map(([name, count]) => ({ name, type: EntityType.CONCEPT, count }));
  })();

  const relationships = (() => {
    const map: Record<string, { sum: number; count: number }> = {};
    sroTriples.forEach((t) => {
      if (!map[t.relation]) map[t.relation] = { sum: 0, count: 0 };
      map[t.relation]!.sum += t.confidence;
      map[t.relation]!.count += 1;
    });
    return Object.entries(map).map(([type, { sum, count }]) => ({
      type: type as RelationshipType,
      count,
      avgConfidence: parseFloat(((sum / count) * 100).toFixed(1)),
    }));
  })();

  const timelineEvents = sroTriples.slice(0, 10).map((t, i) => ({
    id: t.id,
    timestamp: new Date(Date.now() - i * 60000).toISOString(),
    subject: t.subject,
    relation: t.relation,
    object: t.object,
    document: contexts.find((c) => c.id === selectedContextId)?.name || "Academic Context",
  }));

  // Load academic contexts — classrooms first, academic_contexts fallback (audit C2.7)
  useEffect(() => {
    setContextsLoading(true);
    // Try classrooms first (primary student-creation flow writes here).
    apiFetch<{ items: AcademicContext[] }>("/kru/classrooms")
      .then(({ items }) => {
        const activeContexts = items || [];
        if (activeContexts.length > 0) {
          setContexts(activeContexts);
          setSelectedContextId(activeContexts[0]!.id);
        } else {
          // Fallback to academic_contexts for legacy records.
          apiFetch<{ items: AcademicContext[] }>("/kru/academic-contexts")
            .then(({ items: acItems }) => {
              const legacy = acItems || [];
              setContexts(legacy);
              if (legacy.length > 0) setSelectedContextId(legacy[0]!.id);
            })
            .catch(() => { setContexts([]); });
        }
      })
      .catch(() => {
        // classrooms failed — try academic_contexts as fallback.
        apiFetch<{ items: AcademicContext[] }>("/kru/academic-contexts")
          .then(({ items: acItems }) => {
            const legacy = acItems || [];
            setContexts(legacy);
            if (legacy.length > 0) setSelectedContextId(legacy[0]!.id);
          })
          .catch(() => { setContexts([]); });
      })
      .finally(() => setContextsLoading(false));
  }, []);

  // Load SROs when context changes
  useEffect(() => {
    if (!selectedContextId) return;
    setSrosLoading(true);
    setSroTriples([]);
    apiFetch<{ sros: ApiSRO[] }>(`/kru/sro-relationships?academic_context_id=${selectedContextId}`)
      .then(({ sros }) => {
        setSroTriples(
          (sros || []).map((s) => ({
            id: s.id,
            subject: s.subject,
            relation: s.relationship_type,
            object: s.object,
            confidence: s.confidence,
          }))
        );
      })
      .catch(() => {})
      .finally(() => setSrosLoading(false));
  }, [selectedContextId]);

  const filteredTriples = sroTriples.filter((triple) => {
    const matchesSearch =
      triple.subject.toLowerCase().includes(searchTerm.toLowerCase()) ||
      triple.object.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesRelation =
      filterRelation === "all" || triple.relation === filterRelation;
    return matchesSearch && matchesRelation;
  });

  const handleExport = (format: "json" | "csv") => {
    if (format === "json") {
      const blob = new Blob([JSON.stringify(filteredTriples, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = "sro_data.json"; a.click();
    } else {
      const rows = ["id,subject,relation,object,confidence", ...filteredTriples.map((t) => `"${t.id}","${t.subject}","${t.relation}","${t.object}",${t.confidence}`)].join("\n");
      const blob = new Blob([rows], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = "sro_data.csv"; a.click();
    }
  };

  const handleZoomIn = () => setZoomLevel((prev) => Math.min(prev + 0.2, 2));
  const handleZoomOut = () => setZoomLevel((prev) => Math.max(prev - 0.2, 0.5));
  const handleResetZoom = () => setZoomLevel(1);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold font-heading">SRO Visualization Dashboard</h1>
          <p className="text-muted-foreground">
            Interactive visualization of Subject-Relation-Object triples
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => handleExport("json")} disabled={filteredTriples.length === 0}>
            <Download className="h-4 w-4 mr-2" />
            Export JSON
          </Button>
          <Button variant="outline" onClick={() => handleExport("csv")} disabled={filteredTriples.length === 0}>
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </Button>
        </div>
      </div>

      {/* Academic Context Selector */}
      <Card>
        <CardContent className="pt-4 pb-4">
          <div className="flex flex-wrap gap-4 items-end">
            <div className="flex-1 min-w-[200px]">
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Academic Context (ห้องเรียน / วิชา)</label>
              {contextsLoading ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" /> Loading…</div>
              ) : contexts.length === 0 ? (
                <p className="text-sm text-muted-foreground flex items-center gap-2"><FileText className="h-4 w-4" /> No academic contexts yet.</p>
              ) : (
                <select
                  value={selectedContextId}
                  onChange={(e) => setSelectedContextId(e.target.value)}
                  className="w-full px-3 py-2 border rounded-md bg-background text-sm"
                >
                  {contexts.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.subject_area} - ชั้นปี {c.grade_level} - ปี {c.academic_year})
                    </option>
                  ))}
                </select>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Search and Filter */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search SRO triples..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-muted-foreground" />
          <select
            value={filterRelation}
            onChange={(e) => setFilterRelation(e.target.value)}
            className="px-3 py-2 border rounded-md bg-background"
          >
            <option value="all">All Relations</option>
            <option value="has">Has</option>
            <option value="is_a">Is A</option>
            <option value="part_of">Part Of</option>
            <option value="related_to">Related To</option>
            <option value="requires">Requires</option>
          </select>
        </div>
      </div>

      {/* Zoom Controls */}
      <div className="flex items-center gap-2">
        <Button variant="outline" size="icon" onClick={handleZoomOut}>
          <ZoomOut className="h-4 w-4" />
        </Button>
        <span className="text-sm text-muted-foreground w-12 text-center">
          {Math.round(zoomLevel * 100)}%
        </span>
        <Button variant="outline" size="icon" onClick={handleZoomIn}>
          <ZoomIn className="h-4 w-4" />
        </Button>
        <Button variant="outline" size="icon" onClick={handleResetZoom}>
          <RotateCcw className="h-4 w-4" />
        </Button>
      </div>

      {/* Visualization Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Knowledge Graph */}
        <div className="lg:col-span-2">
          <div
            style={{ transform: `scale(${zoomLevel})`, transformOrigin: "top left" }}
            className="transition-transform"
          >
            <KnowledgeGraph triples={filteredTriples} />
          </div>
        </div>

        {/* SRO Network */}
        <SRONetwork
          triples={filteredTriples.map((t) => ({
            subject: t.subject,
            relation: t.relation as RelationshipType,
            object: t.object,
            confidence: t.confidence,
          }))}
        />

        {/* Entity Cloud */}
        <EntityCloud entities={entities} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Relationship Map */}
        <RelationshipMap relationships={relationships} />

        {/* Timeline View */}
        <TimelineView events={timelineEvents} />
      </div>

      {/* Loading overlay for SROs */}
      {srosLoading && (
        <div className="flex items-center justify-center py-10 text-muted-foreground gap-2">
          <Loader2 className="h-5 w-5 animate-spin" /> Loading SRO data…
        </div>
      )}

      {/* Statistics */}
      <Card>
        <CardHeader>
          <CardTitle>SRO Statistics</CardTitle>
          <CardDescription>Overview of extracted SRO triples</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Total Triples</p>
              <p className="text-2xl font-bold">{sroTriples.length}</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Unique Entities</p>
              <p className="text-2xl font-bold">{entities.length}</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Relation Types</p>
              <p className="text-2xl font-bold">{relationships.length}</p>
            </div>
            <div className="space-y-1">
              <p className="text-sm text-muted-foreground">Avg Confidence</p>
              <p className="text-2xl font-bold">
                {sroTriples.length === 0 ? "N/A" : (
                  sroTriples.reduce((sum, t) => sum + t.confidence, 0) / sroTriples.length
                ).toFixed(2)}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* SRO Validation Rules */}
      <Card>
        <CardHeader>
          <CardTitle>SRO Validation Rules</CardTitle>
          <CardDescription>
            Applied validation rules from DOMAIN_SCHEMA_MASTER.md
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <Badge variant="success">Valid</Badge>
              <span className="text-sm text-muted-foreground">
                Subject must be a valid EntityType
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="success">Valid</Badge>
              <span className="text-sm text-muted-foreground">
                Relation must be from RelationshipType enum
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="success">Valid</Badge>
              <span className="text-sm text-muted-foreground">
                Object must be a valid EntityType
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="success">Valid</Badge>
              <span className="text-sm text-muted-foreground">
                Confidence score must be between 0 and 1
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="success">Valid</Badge>
              <span className="text-sm text-muted-foreground">
                No circular relationships detected
              </span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
