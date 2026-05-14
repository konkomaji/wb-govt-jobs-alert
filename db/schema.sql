CREATE TABLE IF NOT EXISTS jobs (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id         TEXT NOT NULL,
    source_name       TEXT NOT NULL,
    source_url        TEXT NOT NULL,
    layer             TEXT NOT NULL,
    post_name         TEXT NOT NULL,
    department        TEXT,
    district          TEXT,
    vacancies         INTEGER,
    notification_no   TEXT,
    published_date    TEXT,
    apply_start       TEXT,
    apply_end         TEXT,
    exam_date         TEXT,
    pay_level         TEXT,
    min_education     TEXT,
    age_limit_general INTEGER,
    apply_mode        TEXT,
    pdf_url           TEXT,
    full_text         TEXT,
    cadre_type        TEXT DEFAULT 'state',
    post_type         TEXT,
    is_permanent      INTEGER DEFAULT 1,
    parsed_ok         INTEGER DEFAULT 0,
    update_count      INTEGER DEFAULT 0,
    hash              TEXT UNIQUE NOT NULL,
    scraped_at        TEXT NOT NULL,
    notified          INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS scrape_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id   TEXT NOT NULL,
    run_at      TEXT NOT NULL,
    status      TEXT NOT NULL,
    new_jobs    INTEGER DEFAULT 0,
    updated_jobs INTEGER DEFAULT 0,
    error_msg   TEXT
);

CREATE TABLE IF NOT EXISTS job_changes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id        INTEGER NOT NULL,
    field_changed TEXT NOT NULL,
    old_value     TEXT,
    new_value     TEXT,
    changed_at    TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
);

CREATE TABLE IF NOT EXISTS alerts_sent (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id      INTEGER NOT NULL,
    channel     TEXT NOT NULL,
    sent_at     TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
);

CREATE TABLE IF NOT EXISTS pdf_cache (
    pdf_hash        TEXT PRIMARY KEY,
    extracted_text  TEXT NOT NULL,
    page_count      INTEGER,
    ocr_used        INTEGER DEFAULT 0,
    cached_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_jobs_layer    ON jobs(layer);
CREATE INDEX IF NOT EXISTS idx_jobs_district ON jobs(district);
CREATE INDEX IF NOT EXISTS idx_jobs_apply_end ON jobs(apply_end);
CREATE INDEX IF NOT EXISTS idx_jobs_notified ON jobs(notified);
CREATE INDEX IF NOT EXISTS idx_jobs_permanent ON jobs(is_permanent);
