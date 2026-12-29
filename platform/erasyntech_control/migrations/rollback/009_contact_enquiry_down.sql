-- Rollback Migration 009: Contact Lead Capture
DROP INDEX IF EXISTS idx_contact_enquiry_created;
DROP INDEX IF EXISTS idx_contact_enquiry_status_created;
DROP TABLE IF EXISTS contact_enquiry;
