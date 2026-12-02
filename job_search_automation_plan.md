# Job Search Automation — Project Plan

> Started in claude.ai (June 2026), continued with Claude Code. `README.md` covers setup and how to run things; this file tracks **what's built, what's left, and what you learn along the way**.

---

## Current Status (updated 2026-12-02)

**The whole pipeline is built end to end:** scrapers → normalizer → SQLite → Claude scoring → filters → Claude digest + email → FastAPI + Angular dashboard. Phases 0–2 and 5 are done. Phases 3, 4, and 6 are mostly done (see the open items in each).

**Health check (2026-12-02 fresh scrape):**

| Source | Status | Notes |
|---|---|---|
| Arbeitnow | ✅ Working | 300 fetched, 300 new |
| RemoteOK | ✅ Working | 100 fetched, 100 new |
| Remotive | ✅ Working | 16 fetched, 10 new |
| USAJobs | ✅ Working | Few federal Angular roles (1 result), which is expected |
| LinkedIn | 🟡 Search fixed | Was timing out on `networkidle`. Search returns 60 links again. Per-job extraction is untested until the API key is replaced |
| Indeed | ❌ Disabled | Returns `403 Blocked` to automated browsers. Turned off in `main.py` |
| Greenhouse / Lever | ⚪ Not configured | Code works, but `GREENHOUSE_COMPANIES` / `LEVER_COMPANIES` are empty |
| RSS | ⚪ Not configured | `RSS_FEEDS` is empty |

**Database:** 704 jobs (410 new from this scrape, waiting to be scored).

**Auth:** the old API key expired 2026-09-24. The project now authenticates through the `ant` CLI sign-in (`ant auth login`), and the SDK picks that up automatically. **Don't put `ANTHROPIC_API_KEY` back in `.env`:** a set key overrides the sign-in.

### Next Up
1. [x] Fix Claude auth (switched to `ant auth login`, 2026-12-02)
2. [ ] Run `python main.py` to score the 410 new jobs and get a digest
3. [ ] Add 10–20 target companies to `GREENHOUSE_COMPANIES` / `LEVER_COMPANIES`. Only 8 of the first 294 jobs scored ≥ 6, so better sources should beat more volume
4. [x] Daily scheduling via launchd, 7:00 AM, catches up after sleep (2026-12-02). See "Scheduling" below
5. [ ] Salary filter
6. [x] Location filter tightened (2026-12-02): Latin America rejected, whole-word matching (no more "india" in "Indiana" or "uk" in "Milwaukee"), "New England" no longer rejected for containing "england", and the `"Cumberland"` capitalization bug fixed

---

## Project Goal

Build a personal job search pipeline that automatically aggregates listings from multiple sources, deduplicates them, filters by relevance, and delivers a daily digest — so you spend time applying, not searching.

---

## Stack

| Layer | Tool | Why |
|---|---|---|
| Language | Python 3.10+ | Best ecosystem for scraping & automation |
| HTTP APIs | `requests` | Simple, fast, no overhead |
| Dynamic scraping | `Playwright` | Handles JS-heavy sites (LinkedIn) |
| Data | `SQLite` | Lightweight, zero setup, easy to query |
| Scheduling | `APScheduler` or cron | *Not built yet* |
| Alerts | `smtplib` (Gmail) | Email digest of new listings |
| Config | `python-dotenv` | Keep API keys out of code |
| AI | `anthropic` | Claude API for scoring, extraction, digest, cover letters |
| API | `FastAPI` | REST backend for the dashboard |
| Frontend | Angular 17 | Dashboard to browse and track jobs |
| Testing | `pytest` | Python's standard test framework |

---

## Architecture Overview

```
[Data Sources]
      |
      v
[Scrapers / API Clients]   <-- one module per source (scrappers/)
      |
      v
[Normalizer]               <-- standard schema for all listings
      |
      v
[SQLite Database]          <-- INSERT OR IGNORE deduplication
      |
      v
[Claude Scorer]            <-- 0–10 relevance score per job
      |
      v
[Filter Engine]            <-- score, keyword, location filters
      |
      v
[Claude Digest + Email]    <-- narrative summary to your inbox
      |
      v
[FastAPI + Angular]        <-- browse, filter, mark seen/applied
```

---

## Data Sources

### Free / No Auth (JSON APIs)
- **Arbeitnow** — remote/EU-heavy roles ✅
- **Remotive** — remote-only roles ✅
- **RemoteOK** — remote-only tech roles ✅
- **Greenhouse / Lever** — per-company ATS feeds (needs company slugs) ✅ code, ⚪ config
- **RSS feeds** — parser built, no feeds configured yet

### Free with Key
- **USAJobs API** — ✅ working

### Browser Scraping (Playwright)
- **LinkedIn** — 🟡 works, use sparingly (ToS restricts scraping, rate-limits aggressively)
- **Indeed** — ❌ blocks automated browsers (403)

---

## Standard Job Schema

Every source gets normalized to this before hitting the DB:

```python
{
    "id": str,           # hash of (title + company + url)
    "title": str,
    "company": str,
    "location": str,
    "url": str,
    "source": str,       # e.g. "arbeitnow", "usajobs", "linkedin"
    "posted_date": str,  # ISO 8601
    "description": str,
    "salary": str,       # nullable
    "remote": bool,
    "seen": bool,        # have you viewed this listing?
    "applied": bool,
    "notes": str,        # nullable, for your own tracking
    "relevance_score": int  # 0–10, set by Claude after insert
}
```

---

## Build Order (Phased)

### Phase 0 — Python Foundations ✅
> **Coming from Angular/TypeScript?** This phase builds the mental bridges before you touch any scraping or AI code.

- [x] Set up `pyproject.toml` + `venv` (think: `package.json` + `node_modules`)
- [x] Learn Python type hints and `dataclasses` (direct analogue to TypeScript interfaces)
- [x] Set up `pytest` and write a first passing test

---

### Phase 1 — Foundation ✅
- [x] Set up project structure and virtual environment
- [x] Build SQLite schema and DB helper module
- [x] Write normalizer function (raw dict → standard schema)
- [x] Build deduplication logic (hash-based on title + company + url)

**Tests:** ✅ `test_normalizer.py`, ✅ `test_database.py`

---

### Phase 2 — First Data Sources + First Claude Touch ✅
- [x] RSS feed parser (`scrappers/rss.py`) — no feeds configured yet
- [x] USAJobs API client (`scrappers/usajobs.py`)
- [x] Bonus sources: Arbeitnow, Remotive, RemoteOK
- [x] **Claude relevance scoring** (`ai/scorer.py`) — 0–10 score against your target role

**Tests:** ✅ mocked HTTP for every API client, ✅ `test_scorer.py` with fake Claude responses

---

### Phase 3 — Dynamic Scraping + Claude Extraction 🟡
- [x] Playwright scraper for Indeed (`scrappers/indeed.py`) — ❌ now blocked by Indeed, disabled
- [x] Playwright scraper for LinkedIn (`scrappers/linkedin.py`) — wait strategy fixed 2026-12-02
- [x] ATS scrapers for Greenhouse and Lever (`scrappers/greenhouse.py`, `scrappers/lever.py`)
- [x] **Claude HTML extraction** (`ai/extractor.py`) — raw page HTML → standard schema JSON
- [ ] Add target companies to the Greenhouse / Lever lists in `main.py`

**Tests:** ✅ `test_extractor.py` (inline HTML sample), ✅ `test_greenhouse.py`, ✅ `test_lever.py`

---

### Phase 4 — Filtering, Alerts & Claude Digest 🟡
- [x] Keyword filter (title, description)
- [x] Location / remote filter (Providence metro or US remote; non-US filtered out)
- [ ] Salary filter (where available)
- [x] Email digest via Gmail SMTP (`digest.py`)
- [x] **Claude narrative digest** — short editorial summary of the day's best matches
- [x] **Scheduling** — macOS launchd runs the pipeline daily (`scripts/schedule.sh`). Chosen over APScheduler (needs a process left running) and cron (skips runs while the laptop sleeps)

> **You'll learn:** Scheduling, email delivery via SMTP, and how to prompt Claude for a specific tone, length, and structure.

**Tests:** ✅ `test_filters.py`, ❌ digest formatting test (not written yet)

---

### Phase 5 — AI Engineering Deep Dive ✅
- [x] Resume ↔ job description gap analysis (`ai/cover_letter.py` → `analyze_gap`)
- [x] Auto-generate tailored cover letter draft (`ai/cover_letter.py`)
- [x] **Tool use** — Claude calls `search_jobs` against your DB (`ai/agent.py`)
- [x] **Streaming** — cover letters stream token-by-token to the CLI
- [x] **Prompt caching** — resume marked cacheable across calls (see note below)
- [x] **Batch API** — score many listings asynchronously (`python cli.py batch-score`)

> **Caching note:** Opus only caches prompts above a minimum size (a few thousand tokens). The resume is ~600 tokens, so the cache likely isn't triggering. Check `response.usage.cache_read_input_tokens` to confirm.

---

### Phase 6 — Dashboard ✅ (MVP)
- [x] FastAPI endpoint serving job data as JSON (`api/app.py`)
- [x] Angular frontend to browse, filter, and mark jobs as seen / applied (`dashboard/`)

---

## Scheduling (added 2026-12-02)

The pipeline runs **daily at 7:00 AM** via a macOS launchd agent. If the Mac is asleep then, it runs when the Mac wakes. If the Mac is fully shut down, that day's run is skipped.

```bash
scripts/schedule.sh status      # loaded? last exit code + tail of latest log
scripts/schedule.sh run-now     # trigger a run immediately, exactly as launchd would
scripts/schedule.sh install     # (re)install. Edit RUN_HOUR / RUN_MINUTE in the script first to change the time
scripts/schedule.sh uninstall   # stop scheduling
```

- Each run logs to `logs/YYYY-MM-DD_HHMM.log` (git-ignored, deleted after 30 days).
- A failed run shows a macOS notification.
- **When the Claude sign-in expires** (it hard-expires eventually), the run stops right away and the notification says to run `ant auth login`.

---

## Claude Models (updated 2026-12-02)

Model IDs live in **one place**: `ai/common.py`.

| Constant | Model | Used for | Thinking |
|---|---|---|---|
| `FAST_MODEL` | `claude-haiku-5-5` | Scoring, batch scoring, HTML extraction, digest | Turned off (simple, high-volume tasks) |
| `SMART_MODEL` | `claude-opus-5-5` | Cover letters, gap analysis, search agent | Always on. Effort set explicitly; refusal fallbacks enabled |

**What changed in the upgrade** (from Haiku 4.5 / Opus 5):
- Current models can return a *thinking block before the text*, so `response.content[0].text` is unsafe. All code now uses `response_text()` from `ai/common.py`.
- Thinking tokens count toward `max_tokens`, so the Opus calls were raised to 16,000.
- The agent loop now stops safely on `max_tokens` / `refusal` instead of looping with an empty tool result.

---

## Project Structure (actual)

```
newJob/
├── .env                   # API keys — never commit
├── pyproject.toml
├── main.py                # pipeline entry point + source config
├── cli.py                 # ask / cover / gap / batch-score
├── normalizer.py          # raw → standard schema
├── filters.py             # score / keyword / location filtering
├── digest.py              # Claude digest + email
├── resume.txt             # your resume — never commit
├── db/
│   ├── schema.sql
│   └── database.py
├── scrappers/             # one module per source
│   ├── arbeitnow.py  remotive.py  remoteok.py  usajobs.py  rss.py
│   ├── greenhouse.py  lever.py
│   └── indeed.py  linkedin.py      # Playwright
├── ai/
│   ├── common.py          # model IDs + shared helpers
│   ├── scorer.py          # relevance scoring (single + batch)
│   ├── extractor.py       # HTML → schema
│   ├── cover_letter.py    # cover letter + gap analysis (streaming)
│   └── agent.py           # tool-use search agent
├── api/app.py             # FastAPI
├── dashboard/             # Angular 17
└── tests/                 # pytest — all external calls mocked
```

---

## Notes & Reminders

- **Deduplication first** — the same job appears on 3–5 platforms. Hash on `(title + company + url)` to avoid noise.
- **Rate limiting** — keep delays between browser requests, especially on LinkedIn.
- **Respect robots.txt and blocks** — if a site blocks automation (as Indeed does), drop it rather than working around it.
- **Quality over quantity** — the free job boards are noisy. Targeted ATS feeds (Greenhouse/Lever) for companies you actually want will produce more ≥ 6 scores.
- **Test as you go** — mocked tests prove your parsing logic, not that the real API accepts your request. After changing models or API params, also make one cheap live call.

---

*Plan compiled: June 2026 · Last updated: 2026-12-02*
