-- ═══════════════════════════════════════
-- HackBridge — Supabase Schema
-- Run this ONCE in Supabase SQL Editor
-- supabase.com → your project → SQL Editor → paste → Run
-- ═══════════════════════════════════════

-- Projects table
create table if not exists projects (
  id               uuid primary key default gen_random_uuid(),
  name             text not null,
  domain           text not null,
  hackathon        text not null,
  description      text,
  github_url       text not null,
  demo_url         text,
  live_url         text,
  devpost_url      text,
  team_name        text not null,
  team_email       text not null,
  linkedin_url     text,
  funding_ask      text,
  tech_stack       text[] default '{}',
  overall_score    integer default 0,
  score_innovation integer default 0,
  score_technical  integer default 0,
  score_market     integer default 0,
  score_execution  integer default 0,
  summary          text,
  readme_quality   integer default 0,
  suggestions      text[] default '{}',
  hackathon_apis   text[] default '{}',
  interest_count   integer default 0,
  audio_url        text,
  created_at       timestamptz default now()
);

-- Investor interests table
create table if not exists interests (
  id             uuid primary key default gen_random_uuid(),
  project_id     uuid references projects(id) on delete cascade,
  investor_name  text not null,
  investor_email text not null,
  note           text,
  created_at     timestamptz default now()
);

-- Enable Row Level Security
alter table projects  enable row level security;
alter table interests enable row level security;

-- Allow anyone to read projects (public leaderboard)
create policy "Public can read projects"
  on projects for select using (true);

-- Allow anyone to insert projects (open submissions)
create policy "Anyone can submit projects"
  on projects for insert with check (true);

-- Allow anyone to update projects (for score + audio updates)
create policy "Anyone can update projects"
  on projects for update using (true);

-- Allow anyone to insert interests
create policy "Anyone can register interest"
  on interests for insert with check (true);

-- Allow reading interests (for project owners)
create policy "Public can read interests"
  on interests for select using (true);

-- Storage bucket for audio files
insert into storage.buckets (id, name, public)
values ('audio', 'audio', true)
on conflict (id) do nothing;

-- Allow public uploads to audio bucket
create policy "Anyone can upload audio"
  on storage.objects for insert
  with check (bucket_id = 'audio');

-- Allow public reads from audio bucket
create policy "Anyone can read audio"
  on storage.objects for select
  using (bucket_id = 'audio');

-- ═══════════════════════════════════════
-- Done! Your database is ready.
-- ═══════════════════════════════════════

-- ── Solana NFT columns (add to existing projects table)
alter table projects
  add column if not exists nft_mint_address text,
  add column if not exists nft_tx_signature text,
  add column if not exists nft_explorer_url text,
  add column if not exists nft_verified     boolean default false;

-- Done! Projects can now store their Solana NFT proof.

-- ════════════════════════════════════════
-- NEW TABLES — Chat + Comments
-- Run these in Supabase SQL Editor
-- ════════════════════════════════════════

-- Add community rating columns to projects
alter table projects
  add column if not exists community_rating numeric(3,1) default 0,
  add column if not exists comment_count   integer default 0;

-- Chat messages table
create table if not exists messages (
  id           uuid primary key default gen_random_uuid(),
  project_id   uuid references projects(id) on delete cascade,
  sender_name  text not null,
  sender_email text not null,
  sender_role  text not null check (sender_role in ('builder','investor')),
  message      text not null,
  is_read      boolean default false,
  created_at   timestamptz default now()
);

-- Comments / judging table
create table if not exists comments (
  id           uuid primary key default gen_random_uuid(),
  project_id   uuid references projects(id) on delete cascade,
  author_name  text not null,
  author_email text not null,
  author_role  text not null,
  comment      text not null,
  rating       integer default 0 check (rating >= 0 and rating <= 5),
  created_at   timestamptz default now()
);

-- RLS for messages
alter table messages enable row level security;
create policy "Anyone can send messages"  on messages for insert with check (true);
create policy "Anyone can read messages"  on messages for select using (true);
create policy "Anyone can update messages" on messages for update using (true);

-- RLS for comments
alter table comments enable row level security;
create policy "Anyone can add comments"  on comments for insert with check (true);
create policy "Anyone can read comments" on comments for select using (true);

-- Done!
