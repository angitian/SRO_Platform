"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { ArrowLeft, Download, Share2, Printer, Archive, Edit, FileText, Users, Calendar, CheckCircle, AlertCircle, Tag, Plus, Loader2, Zap, RefreshCw, Eye } from "lucide-react";
import Link from "next/link";
import { apiFetch } from "@/lib/api/client";
import { Modal, ModalContent, ModalHeader, ModalTitle } from "@/components/ui/modal";
import { ExamSheetRenderer } from "@/components/exam/exam-sheet-renderer";

interface ExtractionRun {
  id: string;
  plugin_type: string;
  status: string;
  provider: string;
  model: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  sro_count: number;
  text_chunk_count: number;
  duration_seconds: number | null;
}

interface Document {
  id: string;
  name: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  processing_status: string;
  created_at: string;
}

export default function DocumentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const documentId = params.id as string;

  const [document, setDocument] = useState<Document | null>(null);
  const [extractionRuns, setExtractionRuns] = useState<ExtractionRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [runsLoading, setRunsLoading] = useState(true);
  const [sros, setSros] = useState<any[]>([]);
  const [srosLoading, setSrosLoading] = useState(false);

  // Preview States
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [previewQuestions, setPreviewQuestions] = useState<any[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState("");

  const handlePreviewExam = async () => {
    setIsPreviewOpen(true);
    setPreviewLoading(true);
    setPreviewError("");
    setPreviewQuestions([]);
    try {
      const res = await apiFetch<{ items?: any[] }>(`/kru/assessment-items?document_id=${documentId}`);
      if (res.items && res.items.length > 0) {
        setPreviewQuestions(res.items);
      } else {
        setPreviewError("ยังไม่พบข้อมูลข้อสอบในระบบสำหรับเอกสารนี้");
      }
    } catch (err: any) {
      setPreviewError(err?.message || "โหลดข้อมูลข้อสอบไม่สำเร็จ");
    } finally {
      setPreviewLoading(false);
    }
  };

  useEffect(() => {
    loadDocument();
    loadExtractionRuns();
  }, [documentId]);

  const loadDocument = async () => {
    try {
      const data = await apiFetch<Document>(`/documents/${documentId}`);
      setDocument(data);
    } catch (error) {
      console.error("Failed to load document:", error);
    } finally {
      setLoading(false);
    }
  };

  const loadExtractionRuns = async () => {
    setRunsLoading(true);
    try {
      const data = await apiFetch<{ items: ExtractionRun[] }>(`/documents/${documentId}/runs`);
      setExtractionRuns(data.items || []);
      // Auto-select the first completed run if available
      const firstCompleted = data.items?.find((r) => r.status === "completed");
      if (firstCompleted) {
        setSelectedRunId(firstCompleted.id);
        loadSROs(firstCompleted.id);
      }
    } catch (error) {
      console.error("Failed to load extraction runs:", error);
    } finally {
      setRunsLoading(false);
    }
  };

  const loadSROs = async (runId: string) => {
    setSrosLoading(true);
    try {
      const data = await apiFetch<{ sros: any[]; total: number }>(`/documents/runs/${runId}/sros`);
      setSros(data.sros || []);
    } catch (error) {
      console.error("Failed to load SROs:", error);
    } finally {
      setSrosLoading(false);
    }
  };

  const handleAddPluginExtraction = async (pluginType: string) => {
    try {
      await apiFetch(`/documents/${documentId}/runs`, {
        method: "POST",
        body: JSON.stringify({ plugin_types: [pluginType] }),
      });
      loadExtractionRuns();
    } catch (error) {
      console.error("Failed to add plugin extraction:", error);
    }
  };

  const handleRetryRun = async (runId: string) => {
    try {
      await apiFetch(`/documents/runs/${runId}/retry`, {
        method: "POST",
      });
      loadExtractionRuns();
    } catch (error) {
      console.error("Failed to retry run:", error);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <Badge variant="success" className="bg-green-100 text-green-800">Completed</Badge>;
      case "running":
        return <Badge variant="default" className="bg-blue-100 text-blue-800">Running</Badge>;
      case "failed":
        return <Badge variant="destructive">Failed</Badge>;
      case "pending":
        return <Badge variant="secondary">Pending</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link href="/documents">
          <Button variant="ghost" size="icon">
            <ArrowLeft className="h-5 w-5" />
          </Button>
        </Link>
        <div className="flex-1">
          <h1 className="text-3xl font-bold">{document?.file_name || document?.name}</h1>
          <p className="text-muted-foreground">{document?.mime_type}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Download
          </Button>
          <Button variant="outline">
            <Share2 className="h-4 w-4 mr-2" />
            Share
          </Button>
        </div>
      </div>

      {/* Extraction Runs */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Extraction Runs</CardTitle>
              <CardDescription>Plugin extractions performed on this document</CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => loadExtractionRuns()}>
                <RefreshCw className="h-4 w-4 mr-2" />
                Refresh
              </Button>
              <Button size="sm">
                <Plus className="h-4 w-4 mr-2" />
                Add Extraction
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {runsLoading ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading runs…
            </div>
          ) : extractionRuns.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <FileText className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>No extraction runs yet. Add one to get started.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {extractionRuns.map((run) => (
                <div
                  key={run.id}
                  className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                    selectedRunId === run.id ? "border-primary bg-primary/5" : "hover:bg-muted/50"
                  }`}
                  onClick={() => {
                    setSelectedRunId(run.id);
                    if (run.status === "completed") {
                      loadSROs(run.id);
                    }
                  }}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Zap className="h-5 w-5 text-muted-foreground" />
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium capitalize">{run.plugin_type}</span>
                          {getStatusBadge(run.status)}
                        </div>
                        <div className="text-sm text-muted-foreground">
                          {run.provider} • {run.model} • {run.sro_count} SROs
                        </div>
                      </div>
                    </div>
                    {run.status === "completed" && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          handlePreviewExam();
                        }}
                      >
                        <Eye className="h-4 w-4 mr-2" />
                        ดูข้อสอบ
                      </Button>
                    )}
                    {run.status === "failed" && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRetryRun(run.id);
                        }}
                      >
                        <RefreshCw className="h-4 w-4 mr-2" />
                        Retry
                      </Button>
                    )}
                  </div>
                  {run.error_message && (
                    <div className="mt-2 text-sm text-destructive">{run.error_message}</div>
                  )}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* SRO Results */}
      {selectedRunId && (
        <Card>
          <CardHeader>
            <CardTitle>SRO Extraction Results</CardTitle>
            <CardDescription>
              Subject-Relation-Object triples extracted from the document
            </CardDescription>
          </CardHeader>
          <CardContent>
            {srosLoading ? (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading SROs…
              </div>
            ) : sros.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No SROs extracted yet.
              </div>
            ) : (
              <div className="space-y-3">
                {sros.map((sro, index) => (
                  <div key={index} className="flex items-center gap-3 p-4 bg-muted/50 rounded-lg">
                    <CheckCircle className="h-5 w-5 text-green-600 flex-shrink-0" />
                    <div className="flex-1 flex items-center gap-2 flex-wrap">
                      <span className="font-medium text-blue-600">{sro.subject}</span>
                      <span className="text-muted-foreground">{sro.relationship_type}</span>
                      <span className="font-medium text-purple-600">{sro.object}</span>
                    </div>
                    <Badge variant="outline">
                      {(sro.confidence * 100).toFixed(0)}% confidence
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}
      {/* Exam Preview Modal */}
      <Modal open={isPreviewOpen} onOpenChange={setIsPreviewOpen}>
        <ModalContent className="max-w-6xl w-[95vw] max-h-[90vh] overflow-hidden flex flex-col p-6">
          <ModalHeader className="pb-4 border-b border-muted">
            <ModalTitle className="text-xl flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              ตัวอย่างข้อสอบจำลอง: {document?.file_name || document?.name}
            </ModalTitle>
          </ModalHeader>
          
          <div className="flex-1 overflow-y-auto mt-4 pr-1">
            {previewLoading ? (
              <div className="flex flex-col items-center justify-center py-20 gap-3">
                <Loader2 className="h-10 w-10 animate-spin text-primary" />
                <p className="text-sm text-muted-foreground">กำลังโหลดข้อสอบ...</p>
              </div>
            ) : previewError ? (
              <div className="flex flex-col items-center justify-center py-20 text-center gap-3">
                <AlertCircle className="h-12 w-12 text-amber-500" />
                <div className="max-w-md">
                  <h4 className="font-semibold text-base">ไม่พบรายการข้อสอบ</h4>
                  <p className="text-sm text-muted-foreground mt-2">{previewError}</p>
                </div>
              </div>
            ) : (
              <ExamSheetRenderer 
                initialQuestions={previewQuestions} 
                examName={document?.file_name || "Exam Preview"}
              />
            )}
          </div>
        </ModalContent>
      </Modal>
    </div>
  );
}
