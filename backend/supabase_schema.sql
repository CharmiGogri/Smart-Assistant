-- Users table
create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  email text unique not null,
  name text not null,
  avatar_url text,
  role text not null default 'admin' check (role in ('admin', 'superadmin')),
  created_at timestamptz not null default now()
);

-- Transcriptions table
create table if not exists transcriptions (
  id uuid primary key default gen_random_uuid(),
  telegram_user_id text not null,
  telegram_username text,
  file_name text not null,
  file_type text not null,
  duration_seconds integer,
  transcript text,
  summary text,
  status text not null default 'pending' check (status in ('pending', 'processing', 'done', 'failed')),
  error_message text,
  created_at timestamptz not null default now()
);

-- Settings table
create table if not exists settings (
  key text primary key,
  value text not null,
  updated_by uuid references users(id) on delete set null,
  updated_at timestamptz not null default now()
);

-- Indexes
create index if not exists idx_transcriptions_telegram_user on transcriptions(telegram_user_id);
create index if not exists idx_transcriptions_status on transcriptions(status);
create index if not exists idx_transcriptions_created_at on transcriptions(created_at desc);

-- Auto-update updated_at on settings
create or replace function update_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger settings_updated_at
  before update on settings
  for each row execute function update_updated_at();
