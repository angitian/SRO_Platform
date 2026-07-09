-- Add document_id column to assessment_items so we can query items per exam document
-- Run this against the SRO PostgreSQL database before restarting the backend

ALTER TABLE assessment_items
ADD COLUMN IF NOT EXISTS document_id UUID REFERENCES documents(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_assessment_item_document_id
ON assessment_items(document_id);
