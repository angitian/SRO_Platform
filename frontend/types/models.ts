export interface SROTriple {
  subject: string;
  relation: string;
  object: string;
  confidence: number;
}

export interface ExtractionResult {
  id: string;
  source_document: string;
  triples: SROTriple[];
  processing_status: "pending" | "processing" | "completed" | "failed";
  created_at: string;
  completed_at?: string;
}

export interface DocumentUpload {
  id: string;
  filename: string;
  file_size: number;
  content_type: string;
  upload_status: "uploading" | "processing" | "completed" | "failed";
  created_at: string;
}

export interface User {
  id: string;
  email: string;
  name: string;
  role: "admin" | "user" | "viewer";
  created_at: string;
}
