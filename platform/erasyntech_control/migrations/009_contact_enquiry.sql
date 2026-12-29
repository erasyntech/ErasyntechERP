-- Additive Control Plane Migration 009: Contact Lead Capture
-- Reversible via migrations/rollback/009_contact_enquiry_down.sql

CREATE TABLE IF NOT EXISTS contact_enquiry (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL CHECK (char_length(trim(name)) BETWEEN 1 AND 120),
    email TEXT NOT NULL CHECK (char_length(trim(email)) BETWEEN 3 AND 254),
    company TEXT CHECK (company IS NULL OR char_length(company) <= 160),
    subject TEXT NOT NULL CHECK (char_length(trim(subject)) BETWEEN 1 AND 200),
    message TEXT NOT NULL CHECK (char_length(trim(message)) BETWEEN 1 AND 4000),
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'in_review', 'resolved', 'spam')),
    reviewed_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_contact_enquiry_status_created
    ON contact_enquiry (status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_contact_enquiry_created
    ON contact_enquiry (created_at DESC);
