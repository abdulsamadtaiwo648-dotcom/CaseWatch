-- CaseWatch database schema for Neon Postgres (the production database on Vercel).
--
-- It matches app/models.py. The app creates these tables itself on startup, so this file is for
-- setting up a new Neon database by hand, or for checking it. It is safe to run more than once:
-- it creates missing tables and columns and never deletes data.
--
-- Tests check this file against app/models.py (tests/test_neon_schema.py).
--
-- Choices that match the app (do not change without changing app/models.py too):
--   * Dates are TEXT in YYYY-MM-DD form, times are TEXT in HH:MM form.
--   * Yes/no answers are INTEGER: 1 yes, 0 no, NULL not sure.
--   * A case code is sequential: KW-0001, KW-0002, ...
--   * Only hashes are stored: the PIN (PBKDF2) and the device key (SHA-256). Never the real values.
--   * Complaint chat messages are never stored: there is no table for them.
--   * No phone numbers are stored.

CREATE TABLE IF NOT EXISTS cases (
    id                          SERIAL PRIMARY KEY,
    case_code                   TEXT    NOT NULL UNIQUE,
    custody_status              TEXT    NOT NULL CHECK (custody_status IN ('custody', 'bail')),
    arrest_date                 TEXT,
    court_appearance_date       TEXT,    -- the NEXT court date, never the first appearance
    remand_order_date           TEXT,
    remand_review_date          TEXT,
    is_sample                   INTEGER NOT NULL DEFAULT 1,
    helper_relation             TEXT
);

-- Columns added after the first version. Adding them here also updates an older database.
ALTER TABLE cases ADD COLUMN IF NOT EXISTS helper_relation TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS owner_hash TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS pin_hash TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS arrest_time TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS place_of_arrest TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS place_held TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS arrest_recorded_date TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS police_bail_or_court_date TEXT;  -- the FIRST court appearance or police bail
ALTER TABLE cases ADD COLUMN IF NOT EXISTS second_review_date TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS show_cause_hearing_date TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS arraignment_date TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS release_date TEXT;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS capital_offence INTEGER;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS still_on_remand INTEGER;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS remand_extended INTEGER;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS failed_pin_attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE cases ADD COLUMN IF NOT EXISTS locked_until TEXT;  -- ISO time (UTC); NULL when not locked

-- Which devices may open a case. A device is added when it opens the case with its code and PIN.
CREATE TABLE IF NOT EXISTS case_access (
    case_id     INTEGER NOT NULL REFERENCES cases(id),
    device_hash TEXT    NOT NULL,
    added_at    TEXT    NOT NULL,
    PRIMARY KEY (case_id, device_hash)
);

-- Each "Save as sent" record.
CREATE TABLE IF NOT EXISTS sent_requests (
    id          SERIAL PRIMARY KEY,
    case_id     INTEGER NOT NULL REFERENCES cases(id),
    rule_id     TEXT    NOT NULL,
    office      TEXT    NOT NULL,
    draft_text  TEXT    NOT NULL,
    sent_at     TEXT    NOT NULL
);
