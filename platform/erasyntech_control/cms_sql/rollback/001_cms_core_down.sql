-- Rollback for 001_cms_core.sql (CMS M1)
drop table if exists cms_idempotency;
drop table if exists cms_audit_event;
drop table if exists cms_preview_token;
drop table if exists cms_scheduled_job;
drop table if exists cms_emergency_unpublish_blocklist;
drop table if exists cms_publishing_workflow;
drop table if exists cms_slug_redirect;
drop table if exists cms_navigation_menu;
drop table if exists cms_content_translation;
drop table if exists cms_media_asset;
drop table if exists cms_content_revision;
drop table if exists cms_page;
