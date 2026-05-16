# AI Investment Hub

Daily multi-agent investment advisor. A Claude council debates Monte Carlo
simulations to produce structured stock recommendations and (eventually) trade
them through Alpaca.

> **Status:** Phase 0 — scaffolding. Not connected to real money. Do not run
> in `LIVE_AUTO` mode without completing Phases 5–6 (paper forward-test +
> manual-approval period). See `/root/.claude/plans/i-want-to-create-federated-naur.md`
> for the full plan.

## Layout

```
apps/
  web/        Next.js 14 dashboard (TypeScript)
  worker/     Python FastAPI worker — analytics, Monte Carlo, agent council
.claude/
  skills/     Claude Code Skills (project capabilities)
  settings.json
db/
  migrations/ Supabase SQL
infra/        Deploy config (Fly.io for worker, Netlify for web)
archive/      Original AI Boardroom prototype (frozen, do not modify)
```

## Quickstart

```bash
make install         # install web + worker deps
cp .env.example .env # fill in keys
make smoke           # DRY_RUN against 5 tickers, no orders, no LLM cost
make worker          # run FastAPI worker locally
make web             # run Next.js dashboard locally
make test            # pytest + tsc + lint
```

## Modes (`TRADING_MODE` env var)

| Mode             | Orders?              | Default for                |
| ---------------- | -------------------- | -------------------------- |
| `DRY_RUN`        | None, log only       | Local dev, CI              |
| `PAPER`          | Alpaca paper account | First 30+ trading days     |
| `LIVE_MANUAL`    | Live, UI must approve| Weeks 5–8 of real money    |
| `LIVE_AUTO`      | Live, no approval    | Only after explicit signoff|

`KILL_SWITCH=true` halts new orders globally.

## Safety

- Hard caps: 5% NAV per name, 25% per sector, -2% NAV daily-loss circuit breaker
- Restricted list (`db.restricted_list`)
- Earnings blackout (T-1 to T+1)
- Min price $5, min ADV $5M
- All decisions persisted to `audit_log` for review
