-- Run once against an existing SmartHire database before starting the new API.
-- New installations should use database/schema.sql instead.
ALTER TABLE applications
  ADD COLUMN identity_match_score FLOAT NULL,
  ADD COLUMN identity_match_status VARCHAR(50) NULL,
  ADD COLUMN identity_discrepancies JSON NULL;

ALTER TABLE applications
  ADD CONSTRAINT uq_application_candidate_job UNIQUE (candidate_id, job_id);

ALTER TABLE users
  ADD COLUMN password_reset_token_hash VARCHAR(64) NULL,
  ADD COLUMN password_reset_expires_at DATETIME NULL;
