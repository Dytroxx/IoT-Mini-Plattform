create extension if not exists pgcrypto;

create table if not exists devices (
  id uuid primary key default gen_random_uuid(),
  device_id text unique not null,
  name text,
  created_at timestamptz not null default now()
);

create table if not exists readings (
  id uuid primary key default gen_random_uuid(),
  device_id text not null references devices(device_id) on delete cascade,
  ts timestamptz not null,
  temperature numeric,
  humidity numeric,
  status text,
  raw jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_readings_device_ts on readings(device_id, ts desc);