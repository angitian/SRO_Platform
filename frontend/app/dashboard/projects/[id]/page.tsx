"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { DocumentUpload } from "@/components/forms/document-upload";
import { ArrowLeft, FileText, Users, Calendar, Download, Edit, Trash2, CheckCircle, AlertCircle } from "lucide-react";
import Link from "next/link";

export default function ProjectDetailPage() {
  const params = useParams();
  const projectId = params.id as string;

  const [showUploadModal, setShowUploadModal] = useState(false);

  const [project, setProject] = useState({
    id: projectId,
    name: "Grade 10 Mathematics - Algebra",
    description: "Lesson plans for algebra unit covering linear equations and inequalities",
    school: "Bangkok School",
    grade: "Grade 10",
    subject: "Mathematics",
    status: "active" as const,
    documents: 24,
    sros: 156,
    createdAt: "2024-01-15",
    updatedAt: "2024-01-20",
  });

  const [documents, setDocuments] = useState([
    {
      id: "1",
      name: "lesson_1_linear_equations.pdf",
      size: "2.4 MB",
      status: "completed",
      sros: 12,
      accuracy: 94.5,
      uploadedAt: "2024-01-15",
    },
    {
      id: "2",
      name: "lesson_2_inequalities.docx",
      size: "1.8 MB",
      status: "completed",
      sros: 8,
      accuracy: 91.2,
      uploadedAt: "2024-01-16",
    },
    {
      id: "3",
      name: "lesson_3_systems.pdf",
      size: "3.1 MB",
      status: "processing",
      sros: 0,
      accuracy: 0,
      uploadedAt: "2024-01-18",
    },
    {
      id: "4",
      name: "lesson_4_graphing.docx",
      size: "2.0 MB",
      status: "failed",
      sros: 0,
      accuracy: 0,
      uploadedAt: "2024-01-19",
    },
  ]);

  const [sroTriples, setSroTriples] = useState([
    {
      id: "1",
      subject: "Linear Equation",
      relation: "has",
      object: "Slope",
      confidence: 0.95,
      source: "lesson_1_linear_equations.pdf",
    },
    {
      id: "2",
      subject: "Linear Equation",
      relation: "has",
      object: "Y-Intercept",
      confidence: 0.92,
      source: "lesson_1_linear_equations.pdf",
    },
    {
      id: "3",
      subject: "Inequality",
      relation: "has",
      object: "Boundary",
      confidence: 0.88,
      source: "lesson_2_inequalities.docx",
    },
  ]);

  const handleDocumentUpload = (files: File[]) => {
    console.log("Uploading files:", files);
    setShowUploadModal(false);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <Badge variant="success">Completed</Badge>;
      case "processing":
        return <Badge variant="warning">Processing</Badge>;
      case "failed":
        return <Badge variant="destructive">Failed</Badge>;
      default:
        return <Badge>{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link href="/dashboard/projects">
          <Button variant="ghost" size="icon">
            <ArrowLeft className="h-5 w-5" />
          </Button>
        </Link>
        <div className="flex-1">
          <h1 className="text-3xl font-bold">{project.name}</h1>
          <p className="text-muted-foreground">{project.description}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <Edit className="h-4 w-4 mr-2" />
            Edit
          </Button>
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
          <Button variant="destructive">
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </Button>
        </div>
      </div>

      {/* Project Info */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">School</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{project.school}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Grade</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{project.grade}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Subject</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{project.subject}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Status</CardTitle>
          </CardHeader>
          <CardContent>
            {getStatusBadge(project.status)}
          </CardContent>
        </Card>
      </div>

      {/* Document Management */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Documents</CardTitle>
              <CardDescription>Lesson plans and materials for SRO extraction</CardDescription>
            </div>
            <Button onClick={() => setShowUploadModal(true)}>
              <FileText className="h-4 w-4 mr-2" />
              Upload Document
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Document</TableHead>
                <TableHead>Size</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>SROs</TableHead>
                <TableHead>Accuracy</TableHead>
                <TableHead>Uploaded</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {documents.map((doc) => (
                <TableRow key={doc.id}>
                  <TableCell className="font-medium">{doc.name}</TableCell>
                  <TableCell>{doc.size}</TableCell>
                  <TableCell>{getStatusBadge(doc.status)}</TableCell>
                  <TableCell>{doc.sros}</TableCell>
                  <TableCell>{doc.accuracy > 0 ? `${doc.accuracy}%` : "-"}</TableCell>
                  <TableCell>{doc.uploadedAt}</TableCell>
                  <TableCell>
                    <Button variant="ghost" size="sm">
                      View
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* SRO Visualization */}
      <Card>
        <CardHeader>
          <CardTitle>SRO Triples</CardTitle>
          <CardDescription>Extracted Subject-Relation-Object triples</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {sroTriples.map((triple) => (
              <div key={triple.id} className="flex items-center gap-3 p-3 bg-muted/50 rounded-lg">
                <CheckCircle className="h-5 w-5 text-green-600 flex-shrink-0" />
                <div className="flex-1 flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-blue-600">{triple.subject}</span>
                  <span className="text-muted-foreground">{triple.relation}</span>
                  <span className="font-medium text-purple-600">{triple.object}</span>
                </div>
                <Badge variant="outline">
                  {(triple.confidence * 100).toFixed(0)}% confidence
                </Badge>
                <span className="text-xs text-muted-foreground">{triple.source}</span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Team Collaboration */}
      <Card>
        <CardHeader>
          <CardTitle>Team Collaboration</CardTitle>
          <CardDescription>Teachers and team members working on this project</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center">
                  <Users className="h-5 w-5" />
                </div>
                <div>
                  <p className="font-medium">John Smith</p>
                  <p className="text-sm text-muted-foreground">Lead Teacher</p>
                </div>
              </div>
              <Badge variant="default">Owner</Badge>
            </div>
            <div className="flex items-center justify-between p-3 bg-muted/50 rounded-lg">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center">
                  <Users className="h-5 w-5" />
                </div>
                <div>
                  <p className="font-medium">Jane Doe</p>
                  <p className="text-sm text-muted-foreground">Math Teacher</p>
                </div>
              </div>
              <Badge variant="secondary">Editor</Badge>
            </div>
            <Button variant="outline" className="w-full">
              <Users className="h-4 w-4 mr-2" />
              Invite Team Member
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Upload Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-background rounded-lg p-6 max-w-2xl w-full">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold">Upload Documents</h2>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setShowUploadModal(false)}
              >
                ×
              </Button>
            </div>
            <DocumentUpload onUpload={handleDocumentUpload} />
          </div>
        </div>
      )}
    </div>
  );
}
