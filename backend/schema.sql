-- Run this manually if you need to inspect or recreate the schema.
-- The app creates tables automatically on startup via SQLAlchemy.

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    avatar_url VARCHAR,
    role VARCHAR NOT NULL DEFAULT 'admin',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transcriptions (
    id VARCHAR PRIMARY KEY,
    telegram_user_id VARCHAR NOT NULL,
    telegram_username VARCHAR,
    file_name VARCHAR NOT NULL,
    file_type VARCHAR NOT NULL,
    duration_seconds INTEGER,
    transcript TEXT,
    summary TEXT,
    status VARCHAR NOT NULL DEFAULT 'pending',
    error_message VARCHAR,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transcriptions_user ON transcriptions(telegram_user_id);
CREATE INDEX IF NOT EXISTS idx_transcriptions_created ON transcriptions(created_at DESC);

CREATE TABLE IF NOT EXISTS settings (
    key VARCHAR PRIMARY KEY,
    value TEXT NOT NULL,
    updated_by VARCHAR,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
