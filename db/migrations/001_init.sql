-- AI Investment Hub — initial schema (Supabase / Postgres)
-- Run via supabase db push or psql.

create extension if not exists "uuid-ossp";

create table if not exists portfolios (
  id          uuid primary key default uuid_generate_v4(),
  name        text not null,
  mode        text not null check (mode in ('DRY_RUN','PAPER','LIVE_MANUAL','LIVE_AUTO')),
  nav         numeric not null,
  created_at  timestamptz not null default now()
);

create table if not exists positions (
  id            uuid primary key default uuid_generate_v4(),
  portfolio_id  uuid not null references portfolios(id) on delete cascade,
  ticker        text not null,
  qty           numeric not null,
  avg_price     numeric not null,
  opened_at     timestamptz not null default now(),
  closed_at     timestamptz
);
create index if not exists positions_portfolio_idx on positions (portfolio_id);

create table if not exists runs (
  id           uuid primary key default uuid_generate_v4(),
  started_at   timestamptz not null default now(),
  finished_at  timestamptz,
  mode         text not null,
  status       text not null,
  summary      jsonb
);

create table if not exists candidates (
  id              uuid primary key default uuid_generate_v4(),
  run_id          uuid not null references runs(id) on delete cascade,
  ticker          text not null,
  screener_score  numeric,
  mc_stats        jsonb
);
create index if not exists candidates_run_idx on candidates (run_id);

create table if not exists recommendations (
  id                  uuid primary key default uuid_generate_v4(),
  run_id              uuid not null references runs(id) on delete cascade,
  ticker              text not null,
  action              text not null check (action in ('BUY','SELL','HOLD','TRIM')),
  conviction          numeric,
  size_pct_nav        numeric,
  entry               numeric,
  stop_loss           numeric,
  target              numeric,
  horizon_days        int,
  rationale           text,
  council_votes       jsonb,
  guardrail_result    jsonb,
  status              text not null default 'PROPOSED'
                       check (status in ('PROPOSED','APPROVED','REJECTED','EXECUTED')),
  created_at          timestamptz not null default now()
);
create index if not exists recommendations_run_idx on recommendations (run_id);

create table if not exists orders (
  id                 uuid primary key default uuid_generate_v4(),
  recommendation_id  uuid references recommendations(id) on delete set null,
  alpaca_order_id    text,
  side               text not null check (side in ('BUY','SELL')),
  ticker             text not null,
  qty                numeric not null,
  limit_price        numeric,
  status             text not null,
  submitted_at       timestamptz not null default now(),
  filled_at          timestamptz
);
create index if not exists orders_alpaca_idx on orders (alpaca_order_id);

create table if not exists fills (
  id          uuid primary key default uuid_generate_v4(),
  order_id    uuid not null references orders(id) on delete cascade,
  qty         numeric not null,
  price       numeric not null,
  filled_at   timestamptz not null
);

create table if not exists pnl_daily (
  date          date not null,
  portfolio_id  uuid not null references portfolios(id) on delete cascade,
  gross_pnl     numeric,
  net_pnl       numeric,
  exposure      numeric,
  primary key (date, portfolio_id)
);

create table if not exists restricted_list (
  ticker     text primary key,
  reason     text,
  added_at   timestamptz not null default now()
);

create table if not exists kill_switch (
  id        int primary key default 1,
  active    boolean not null default false,
  reason    text,
  set_by    text,
  set_at    timestamptz not null default now(),
  check (id = 1)
);
insert into kill_switch (id, active) values (1, false)
on conflict (id) do nothing;

create table if not exists audit_log (
  id        bigserial primary key,
  ts        timestamptz not null default now(),
  actor     text not null,
  action    text not null,
  payload   jsonb
);
